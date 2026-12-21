"""PreToolUse hook that keeps Claude Code away from secrets.

Installed as /etc/claude-code/claude-secret-guard and run as /usr/bin/python3 -I.
Printing nothing and exiting 0 leaves the call to the normal permission rules.
"""
import fnmatch
import json
import os
import re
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


def refusal_reason(tool_name, tool_input, cwd):
    path = tool_input.get("file_path") or tool_input.get("path")
    if path and is_secret_path(os.path.join(cwd, os.path.expanduser(path))):
        return f"{path} holds secrets."
    glob = tool_input.get("glob")
    if tool_name == "Grep" and glob and is_secret_glob(glob):
        return f"The glob {glob} picks up files that hold secrets."
    return None


def main():
    call = json.load(sys.stdin)
    reason = refusal_reason(call["tool_name"], call["tool_input"], call.get("cwd", ""))
    if reason:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": reason,
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
