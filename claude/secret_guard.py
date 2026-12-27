"""PreToolUse hook that keeps Claude Code away from secrets.

Installed as /etc/claude-code/claude-secret-guard and run as /usr/bin/python3 -I.
Printing nothing and exiting 0 leaves the call to the normal permission rules.
"""
import fnmatch
import json
import os
import re
import shlex
import shutil
import sys

# Secret wherever they are.
SECRET_NAMES = (
    ".env",
    ".envrc",
    ".env.local",
    ".env.*.local",
    ".env.development",
    ".env.dev",
    ".env.test",
    ".env.staging",
    ".env.production",
    ".env.prod",
    "*.key",
    "*-key.pem",
    "*_key.pem",
    "*.private.pem",
    "*.p12",
    "*.pfx",
)
SECRET_HOME_FILES = (
    ".gradle/gradle.properties",
    ".m2/settings.xml",
    ".m2/settings-security.xml",
    ".pypirc",
    ".netrc",
    ".npmrc",
    ".git-credentials",
    ".docker/config.json",
    ".ssh/id_rsa",
    ".ssh/id_ed25519",
    ".ssh/id_ecdsa",
    ".ssh/id_ed25519_sk",
    ".ssh/id_ecdsa_sk",
    ".ssh/id_dsa",
    ".config/gh/hosts.yml",
    ".claude/.credentials.json",
)
SECRET_HOME_FOLDERS = (".aws", ".kube", ".config/op")

# A search glob that matches one of the first and none of the second is after secrets.
SECRET_SAMPLES = tuple(name.replace("*", "x") for name in SECRET_NAMES)
ORDINARY_SAMPLES = ("readme.md", "main.py", "cert.pem", "notes.txt")


# Commands that print secrets, as in the deny rules.
SECRET_COMMANDS = (
    "op *",
    "security find-generic-password *",
    "security find-internet-password *",
    "security dump-keychain *",
    "security export *",
    "gh auth token *",
    "gh auth status *--show-token*",
    "gh auth status -t*",
    "gh auth status * -t*",
    "gh auth git-credential *",
    "git credential fill *",
    "git credential-osxkeychain get *",
    "git config --get-all credential.*",
    "gcloud auth print-access-token *",
    "gcloud auth print-identity-token *",
    "gcloud auth application-default print-access-token *",
    "aws configure export-credentials *",
    "aws configure get *key*",
    "aws configure get *token*",
    "kubectl get secret *",
    "kubectl get secrets *",
    "kubectl get secret/*",
)
# These may name a secret file: none of them shows what is in it.
HARMLESS_COMMANDS = ("echo", "printf", "ls", "stat", "touch", "test", "[", "[[", "git rm", "git check-ignore")
# Options that make `find` run a command or read a file.
FIND_ACTIONS = ("-exec", "-execdir", "-ok", "-okdir", "-files0-from")
# The `git log` options known to show no file contents.
NAME_ONLY_LOG_OPTION = re.compile(
    r"--|-s|-\d+|-n\d+"
    r"|--(oneline|stat|follow|all|name-only|name-status|full-history|graph|decorate|reverse|no-patch)"
    r"|--(format|pretty|since|until|author|max-count|diff-filter)=.*"
)
# Words that run the rest of the line, with their options that take a value.
WRAPPERS = {
    **{word: () for word in ("if", "then", "else", "elif", "while", "until", "do", "!", "{")},
    "command": (),
    "exec": (),
    "nohup": (),
    "time": (),
    "caffeinate": (),
    "env": ("-u", "-C"),
    "sudo": ("-u", "-g"),
    "nice": ("-n",),
    "timeout": ("-s", "-k"),
    "stdbuf": ("-i", "-o", "-e"),
    "xargs": ("-I", "-n", "-P", "-L", "-E", "-d", "-s"),
}
# Options whose value is the next word. Missing one can hide the subcommand after it.
VALUE_OPTIONS = {
    "git": ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--attr-source"),
    "aws": (
        "--profile",
        "--region",
        "--output",
        "--endpoint-url",
        "--query",
        "--color",
        "--ca-bundle",
        "--cli-read-timeout",
        "--cli-connect-timeout",
        "--cli-binary-format",
        "--cli-error-format",
    ),
    "gcloud": (
        "--project",
        "--account",
        "--configuration",
        "--format",
        "--verbosity",
        "--impersonate-service-account",
        "--billing-project",
        "--flags-file",
        "--flatten",
        "--access-token-file",
        "--trace-token",
    ),
    "kubectl": ("-n", "--namespace", "--context", "--cluster", "--user", "-l", "--selector", "-o", "--output"),
}
# The option whose value is code to run, alone or after letters that take no value, as in -ne.
INLINE_CODE = {
    "node": r"-p?e|-p|--eval|--print",
    "python": r"-c",
    "python3": r"-c",
    "ruby": r"-[aclnpsw]*e",
    "perl": r"-[aclnpsw]*[eE]",
}
SHELLS = ("sh", "bash", "zsh", "dash", "ksh")
ASSIGNMENT = re.compile(r"[A-Za-z_]\w*\+?=")
REDIRECT = re.compile(r"<<<|<>|<&|<|>>|>&|>\||>|&>>|&>")
SEPARATOR_CHARACTERS = ";&|()<>\n"
HEREDOC = re.compile(r"""(?<![<\d])<<(?!<)-?[ \t]*(['"]?)([A-Za-z_][\w-]*)\1""")
COMMENT = re.compile(r"(?:^|\s)#")
SHELL_ON_LINE = re.compile(r"(?:^|[|;&(])\s*(?:\S*/)?(?:ba|z|da|k)?sh\b")


def matches_any(name, patterns):
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def is_secret_path(path):
    # Lower case throughout: the macOS filesystem ignores case.
    home = os.path.expanduser("~")
    full = os.path.normpath(os.path.expanduser(path))
    for candidate in (full, os.path.realpath(full)):
        if matches_any(os.path.basename(candidate).lower(), SECRET_NAMES):
            return True
        relative = os.path.relpath(candidate, home).lower()
        if relative in SECRET_HOME_FILES:
            return True
        if any(relative == folder or relative.startswith(folder + "/") for folder in SECRET_HOME_FOLDERS):
            return True
    return False


def expand_braces(glob):
    found = re.search(r"\{([^{}]*)\}", glob)
    if not found:
        return [glob]
    before, after = glob[: found.start()], glob[found.end() :]
    return [
        expanded
        for option in found.group(1).split(",")
        for expanded in expand_braces(before + option + after)
    ]


def is_secret_glob(glob):
    for pattern in expand_braces(glob.lower()):
        name = [pattern.rsplit("/", 1)[-1]]
        if any(matches_any(sample, name) for sample in SECRET_SAMPLES) and not any(
            matches_any(sample, name) for sample in ORDINARY_SAMPLES
        ):
            return True
    return False


def extract_heredocs(script):
    """Splits off here-document bodies, returning the rest and (line, quoted, body) for each."""
    lines = script.split("\n")
    kept, heredocs = [], []
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        for quote, delimiter in HEREDOC.findall(line):
            end = next((i for i in range(index, len(lines)) if lines[i].strip() == delimiter), None)
            if end is not None:
                heredocs.append((line, bool(quote), "\n".join(lines[index:end])))
                index = end + 1
        kept.append(HEREDOC.sub("", line))
    return "\n".join(kept), heredocs


def join_continued_lines(script):
    joined = []
    continues = False
    for line in script.split("\n"):
        line = joined.pop() + line if continues else line
        backslashes = len(line) - len(line.rstrip("\\"))
        ends_in_backslash = backslashes % 2 == 1
        # The shell runs the line after a comment on its own.
        continues = ends_in_backslash and not COMMENT.search(line)
        joined.append(line[:-1] if ends_in_backslash else line)
    return "\n".join(joined)


def substitutions(script):
    """The commands inside $(...) and backticks that the shell would run."""
    index, quote = 0, None
    while index < len(script):
        character = script[index]
        if character == "\\" and quote != "'":
            index += 2
            continue
        if quote == "'":
            quote = None if character == "'" else quote
        elif character == "'" and quote is None:
            quote = "'"
        elif character == '"':
            quote = None if quote else '"'
        elif script.startswith("$(", index):
            depth, end = 1, index + 2
            while end < len(script) and depth:
                depth += {"(": 1, ")": -1}.get(script[end], 0)
                end += 1
            yield script[index + 2 : end - 1]
            index = end
            continue
        elif character == "`":
            end = script.find("`", index + 1)
            if end != -1:
                yield script[index + 1 : end]
                index = end
        index += 1


def simple_commands(script):
    """Each command as its words and its redirections."""
    lexer = shlex.shlex(script, posix=True, punctuation_chars=SEPARATOR_CHARACTERS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words, redirects, operator = [], [], None
    for token in lexer:
        if REDIRECT.fullmatch(token):
            operator = token
        elif token and not token.strip(SEPARATOR_CHARACTERS):
            yield words, redirects
            words, redirects, operator = [], [], None
        elif operator:
            redirects.append((operator, token))
            operator = None
        else:
            words.append(token)
    yield words, redirects


def strip_wrappers(words):
    """Drops assignments and wrappers, leaving the command that is run."""
    words = list(words)
    while words:
        name = os.path.basename(words[0])
        if ASSIGNMENT.match(words[0]):
            words.pop(0)
        elif name == "mise" and words[1:2] in (["exec"], ["x"]) and "--" in words:
            words = words[words.index("--") + 1 :]
        elif name in WRAPPERS:
            words.pop(0)
            while words and words[0].startswith("-"):
                if words.pop(0) in WRAPPERS[name] and words:
                    words.pop(0)
            if name == "timeout":
                words = words[1:]
        else:
            break
    return words


def without_leading_options(words):
    """The command without its folder or the options before its subcommand."""
    name, arguments = os.path.basename(words[0]), words[1:]
    while arguments and arguments[0].startswith("-"):
        takes_value = arguments[0] in VALUE_OPTIONS.get(name, ())
        arguments = arguments[2 if takes_value else 1 :]
    return [name, *arguments]


def lists_names_only(words):
    """Whether a command shows the names of files but nothing in them."""
    if os.path.basename(words[0]) == "find":
        return not any(word in FIND_ACTIONS for word in words)
    command = without_leading_options(words)
    if command[:2] == ["git", "log"]:
        return all(NAME_ONLY_LOG_OPTION.fullmatch(word) for word in command if word.startswith("-"))
    return command[:2] == ["git", "ls-files"]


def without_options(words):
    """The arguments that are neither an option nor an option's value."""
    value_options = VALUE_OPTIONS.get(os.path.basename(words[0]), ())
    kept, arguments = [], iter(words[1:])
    for argument in arguments:
        if not argument.startswith("-"):
            kept.append(argument)
        elif argument in value_options:
            next(arguments, None)
    return kept


def gets_kubernetes_secret(words):
    arguments = without_options(words)
    if os.path.basename(words[0]) != "kubectl" or "get" not in arguments:
        return False
    resources = ",".join(arguments[arguments.index("get") + 1 :]).split(",")
    return any(re.split("[/.]", resource)[0] in ("secret", "secrets") for resource in resources)


def prints_secret(words):
    command = " ".join(without_leading_options(words))
    return gets_kubernetes_secret(words) or any(matches_rule(command, rule) for rule in SECRET_COMMANDS)


def matches_rule(command, rule):
    # As in the deny rules, a trailing " *" also matches no arguments.
    return fnmatch.fnmatchcase(command, rule) or (rule.endswith(" *") and command == rule[:-2])


def expand_home(word):
    return os.path.expanduser(word.replace("${HOME}", "~").replace("$HOME", "~"))


def is_secret_word(word, folders):
    """Whether an argument names a secret file, alone or as in --env-file=.env, @.env and HEAD:.env."""
    pieces = (word, word.partition("=")[2], word.partition("@")[2])
    # Text with spaces, such as a commit message, is not a list of paths.
    around_colons = [part for piece in pieces if not re.search(r"\s", piece) for part in piece.split(":")]
    for candidate in (*pieces, *around_colons):
        candidate = expand_home(candidate)
        is_prose = any(c.isspace() for c in candidate) and not candidate.startswith(("/", "~", "./"))
        if not candidate or is_prose:
            continue
        if any(c in candidate for c in "*?[{"):
            if is_secret_glob(candidate):
                return True
        elif any(is_secret_path(os.path.join(folder, candidate)) for folder in folders):
            return True
    return False


def changed_folder(words, folder):
    """Where `cd` or `pushd` leads from a folder."""
    if len(words) == 1:
        return expand_home("~")
    target = next((word for word in words[1:] if not word.startswith("-")), "")
    return os.path.join(folder, expand_home(target))


def without_jq_filter(arguments):
    if any(re.match(r"-[A-Za-z]*f|--from-file", argument) for argument in arguments):
        return arguments
    for index, argument in enumerate(arguments):
        if not argument.startswith("-"):
            return arguments[:index] + arguments[index + 1 :]
    return arguments


def without_inline_code(arguments, code_option):
    for index, argument in enumerate(arguments):
        if not argument.startswith("-"):
            # A script's own options start here.
            return arguments
        if re.fullmatch(code_option, argument):
            return arguments[: index + 1] + arguments[index + 2 :]
    return arguments


def possible_files(words):
    """The words that may name a file."""
    name = os.path.basename(words[0]) if words else ""
    if name == "jq":
        return without_jq_filter(words[1:])
    if name in INLINE_CODE:
        return without_inline_code(words[1:], INLINE_CODE[name])
    return words


def shell_script(words):
    """The script a command hands to a shell, if it does."""
    name, arguments = os.path.basename(words[0]), words[1:]
    if name == "eval":
        return " ".join(arguments)
    if name in SHELLS:
        for index, argument in enumerate(arguments):
            if re.fullmatch(r"-[a-z]*c[a-z]*", argument):
                return next((a for a in arguments[index + 1 :] if not a.startswith("-")), None)
    return None


def mentions_secret(script, folders):
    """A rough check for a script that cannot be parsed."""
    words = [word for word in re.split(r"""[\s'"`;&|()<>]+""", script) if word]
    names = {os.path.basename(word) for word in words}
    return any(
        all(part in names for part in rule.split() if "*" not in part) for rule in SECRET_COMMANDS
    ) or any(is_secret_word(word, folders) for word in words)


def first_refusal(scripts, folders):
    return next(filter(None, (command_refusal(script, folders) for script in scripts)), None)


def command_refusal(script, folders, is_whole_call=False):
    # Every folder visited so far: a `cd` may be undone, as in a subshell, so each word is checked against all.
    folders = list(folders)
    script, heredocs = extract_heredocs(script)
    script = join_continued_lines(script)
    nested = list(substitutions(script))
    for line, quoted, body in heredocs:
        if SHELL_ON_LINE.search(line):
            nested.append(body)
        elif not quoted:
            nested.extend(substitutions(body))
    try:
        commands = [command for command in simple_commands(script) if any(command)]
    except ValueError:
        if mentions_secret(script, folders):
            raise
        return first_refusal(nested, folders)
    # Otherwise the names could be handed to a command that reads the files.
    is_alone = is_whole_call and len(commands) == 1 and not nested
    for words, redirects in commands:
        words = strip_wrappers(words)
        harmless = False
        if words:
            if prints_secret(words):
                return f"`{os.path.basename(words[0])}` here would print secrets."
            inner = shell_script(words)
            if inner:
                reason = command_refusal(inner, folders)
                if reason:
                    return reason
            command = " ".join(without_leading_options(words))
            harmless = any(command == h or command.startswith(h + " ") for h in HARMLESS_COMMANDS)
            harmless = harmless or (is_alone and lists_names_only(words))
        # The first word is checked too: a quoted `;` is taken for a separator, making a file look like a command.
        named = [] if harmless else possible_files(words) + [target for operator, target in redirects if operator != "<<<"]
        named += [target for operator, target in redirects if operator in ("<", "<>")]
        for word in named:
            if is_secret_word(word, folders):
                return f"The command names {word}, which holds secrets."
        if words and words[0] in ("cd", "pushd"):
            folders.append(changed_folder(words, folders[-1]))
    return first_refusal(nested, folders)


def refusal_reason(tool_name, tool_input, cwd):
    if tool_name in ("Bash", "Monitor"):
        return command_refusal(tool_input.get("command") or "", [cwd], is_whole_call=True)
    path = tool_input.get("file_path") or tool_input.get("path")
    if path and is_secret_path(os.path.join(cwd, os.path.expanduser(path))):
        return f"{path} holds secrets."
    glob = tool_input.get("glob")
    if tool_name == "Grep" and glob and is_secret_glob(glob):
        return f"The glob {glob} picks up files that hold secrets."
    return None


def advice():
    text = (
        "Do not work around this. If it is needed, ask the user to run the command "
        "themselves in a separate terminal (not with `!`)."
    )
    if shutil.which("op"):
        text += " Suggest `op run` or `op inject`, so the secret stays out of files and output."
    return text


def check():
    call = json.load(sys.stdin)
    reason = refusal_reason(call["tool_name"], call["tool_input"], call.get("cwd", ""))
    if reason:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": f"{reason} {advice()}",
                    }
                }
            )
        )


def main():
    try:
        check()
    except Exception as error:
        # Exit code 2 blocks the call.
        print(f"The secret guard could not read this call ({error}). {advice()}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
