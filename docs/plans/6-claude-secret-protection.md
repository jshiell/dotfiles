# Plan 6: Keep Claude Code away from secrets

Status: approved.

## Problem

Claude Code must not read common secret locations (such as `.env` files) or run secret-printing commands (such as `op` and `security find-generic-password`). When a secret is needed, Claude must ask the user to run the command in their own terminal, using `op run` or `op inject` if `op` is installed.

Today:
- Nothing in `nono/profiles/claude-code-local.json` or `claude-code-sandbox.json` blocks `.env` files, `op` or secret environment variables.
- nono's inherited groups already deny folders such as `~/.ssh`, `~/.aws`, `~/.kube` and `~/.config/op` (`nono profile groups deny_credentials`).
- `claude-code-local.json:26` gives Claude `~/.config/gh`, and the stock profile gives it `~/Library/Keychains`.
- `~/.claude/settings.json` is not in this repo, has no deny rules, and sandboxed Claude can write to it.
- `agents/instructions.md` says nothing about secrets.

## Findings

Claude Code 2.1.353 (docs at code.claude.com: permissions, hooks):
- Deny rules apply in every mode and to subagents, and no lower settings file can undo them. `//` anchors a path at the filesystem root, `~/` at home.
- Read rules cover Read, Edit, Write and file commands such as `cat`, but not NotebookEdit, and not scripts that open files.
- `Bash(op *)` also matches bare `op`, but misses `/opt/homebrew/bin/op` and `sh -c 'op ...'`.
- A PreToolUse hook can refuse a call and give a reason. It fails open unless it sets `onFailure: "block"`. Exec form (`command` plus `args`) avoids a shell.
- A `Monitor` call carries `command`, or only `ws`.
- Files in `managed-settings.d/` are merged after `managed-settings.json`. Server-managed or MDM settings take the place of these files entirely.
- Claude Code reads its own login with `security find-generic-password` (string in the binary).

nono 0.84.0, spiked on this Mac:
- `filesystem.deny` globs block existing and newly created `.env` files, including nested ones. `.env.example` stays readable when names are listed.
- A command policy with `from.session: "deny"` blocks `op` by name, by full path and from a child process. A command that is not installed is skipped with a warning.
- `environment.deny_vars` strips matching variables. Matching is case-sensitive unless `case_insensitive_vars` is true (`nono profile guide`).
- `/usr/bin/python3 -I` runs inside a `default` sandbox.
- The sandbox cannot read `/usr/local/libexec` under `claude-code-local`, `nolabs-ai/claude` or `default`, so a hook there fails closed. It can read `/etc` (cycle 1 spike).
- A managed hook in `/etc/claude-code` runs inside `claude-code-local` (cycle 1 spike; seen on Bash calls).

nono on Linux (`nono profile guide`, **not tested**):
- Landlock cannot deny a file inside an allowed folder, and nono refuses to start if a profile tries. So file denies go under `platform_overrides.macos`.

## Decisions

1. **Three layers: managed deny rules, a hook, and nono** (user). Rules alone are easy to get around.
2. **Rules and hook go in managed settings** (user). Root-owned, so Claude cannot edit them.
3. **Also block token-printing commands, tool credential files and secret environment variables** (user). The lists are below.
4. **Sample env files stay readable** (user). Real variants are listed by name.
5. **`security` is blocked by rules and hook only** (user). A nono block risks Claude's login.
6. **A command that names a secret file is refused, except harmless ones** (user). Harmless: `echo`, `printf`, `ls`, `stat`, `touch`, `test`, `git rm`, `git check-ignore`. An input redirect (`< .env`, `$(<.env)`) is always refused. So `cp .env.example .env` is refused.
7. **Keys are matched by private-key names** (user): `*.key`, `*-key.pem`, `*_key.pem`, `*.private.pem`, `*.p12`, `*.pfx`. Other `*.pem` files stay readable. nono does not deny keys, so test fixtures keep working.
8. **The hook is `/etc/claude-code/claude-secret-guard`** on both systems, run in exec form as `/usr/bin/python3 -I`, standard library only, with a 10 second timeout. It is one file with its own pattern table: Python 3.9 syntax, no imports from the repo (`secret_cases.py` is test data only). One settings file serves both systems.
9. **Settings install as `managed-settings.d/50-secret-guard.json`**, so no existing managed file needs merging.
10. **No `NotebookEdit` in the hook.** Read rules skip it, but notebooks are not on the secret list.
11. **Token-printing commands are rules and hook only.** nono would have to sandbox `gh` and friends separately.
12. **`~/.config/gh/hosts.yml` is not denied by nono**, because `gh` needs its config folder.
13. **Variables stripped:** `*_TOKEN`, `*_API_KEY`, `*_ACCESS_KEY*`, `*SECRET*`, `*PASSWORD*`, `*_PAT`, ignoring case.
14. **`~/.ssh` and `~/.claude` are not denied wholesale.** Claude needs known hosts, config, memory and plans.
15. **The hook is a guard against ordinary mistakes, not a shell parser.** It does not look inside `python -c` and the like.
16. **opencode and Codex are out of scope.**
17. **Rejected review finding: a `make check-managed` drift check.** Optional extra; can be added later.

## Secret files

| Where | Names | nono (macOS) |
| --- | --- | --- |
| Anywhere | `.env`, `.envrc`, `.env.local`, `.env.*.local`, `.env.development`, `.env.dev`, `.env.test`, `.env.staging`, `.env.production`, `.env.prod` | under `$WORKDIR` |
| Anywhere | the key names in decision 7 | no |
| Home | `.gradle/gradle.properties`, `.m2/settings.xml`, `.m2/settings-security.xml`, `.pypirc` | yes |
| Home | `.netrc`, `.npmrc`, `.git-credentials`, `.docker/config.json`, `.aws/**`, `.kube/**`, `.config/op/**` | already denied |
| Home | `.ssh/id_rsa`, `id_ed25519`, `id_ecdsa`, `id_ed25519_sk`, `id_ecdsa_sk`, `id_dsa` | already denied |
| Home | `.config/gh/hosts.yml`, `.claude/.credentials.json` | no |

All are in the rules and the hook. "Anywhere" rules are written `Read(//**/name)`, home rules `Read(~/name)`.

## Secret commands

Each line is a `Bash(...)` rule. The hook also catches the forms a rule misses.

- `op *`
- `security find-generic-password *`, `security find-internet-password *`, `security dump-keychain *`, `security export *`
- `gh auth token *`, `gh auth status *--show-token*`, `gh auth status *-t*`, `gh auth git-credential *`
- `git credential fill *`, `git credential-osxkeychain get *`, `git config --get-all credential.*`
- `gcloud auth print-access-token *`, `gcloud auth print-identity-token *`, `gcloud auth application-default print-access-token *`
- `aws configure export-credentials *`, `aws configure get *key*`, `aws configure get *token*`
- `kubectl get secret *`, `kubectl get secrets *`, `kubectl get secret/*`

## Cycles (one commit each, suite green at every commit)

### 0. Commit this plan

### 1. Spike: the hook runs inside nono

- No test: throwaway, only the findings are committed.
- The user installs a hook that allows everything as `managed-settings.d/00-spike.json` (exec form, timeout, `onFailure: "block"`), with its script in `/usr/local/libexec`.
- Check: under `claude-code-local`, Read and Bash work, the hook ran, and the delay is tolerable. Then `sudo rm` both spike files.
- If it fails, stop and revise the plan. Record the result in Findings.

### 2. Test runner and a hook that allows

- Test: `claude/test_secret_guard.py`: a harmless Read exits 0 with no refusal. The test helper copies `secret_guard.py` alone to a temporary folder and runs it as `/usr/bin/python3 -I <copy>`, as installed. Every later hook test uses it.
- Change: `claude/secret_guard.py`, and a `test` target in `Makefile` running `python3 -m unittest discover -s claude`.

### 3. Hook refuses secret files

- Test: one table of (rule, example path) in `claude/secret_cases.py`. Read, Edit, Write and Grep `path` of each example are refused, as is a Grep whose `glob` matches a secret name. Allowed: `.env.example`, `.env.sample`, `.env.template`, `src/env.py`, `cert.pem`, `~/.ssh/config`, `~/.ssh/id_ed25519.pub`, a `~/.claude` memory file.
- Change: a path pattern table in `claude/secret_guard.py`. Refusal is `permissionDecision: "deny"`.

### 4. Hook refuses secret commands

- Test: add (rule, example command) rows for every rule under "Secret commands". Also refused: `/opt/homebrew/bin/op`, `sh -c 'op item list'`, `FOO=1 env -i op run`, `echo $(op read x)`, `timeout 5 op read x`, `xargs op`, `mise exec -- op`, `cat .env`, `cp .env.example .env`, `echo x < .env`. Allowed: `git commit -m "ignore .env files"`, `echo .env >> .gitignore`, `git rm --cached .env`, `ls -la .env`, `grep -n option x`, `gh pr view`, `security help`, `aws configure get region`, and `Monitor` with only `ws`. `Monitor` with a refused `command` is refused.
- Change: command checking with `shlex`: skip assignments and wrappers, compare base names, recurse into `-c` and `$(...)`.

### 5. Refusal tells Claude what to ask for

- Test: run the hook with a set `PATH`. The reason asks the user to run the command in a separate terminal (not with `!`). With a fake `op` on the path it names `op run` and `op inject`; without, neither.
- Change: `claude/secret_guard.py`.

### 6. Unreadable input is refused

- Test: a command `shlex` cannot split that mentions a blocked command exits 2 with a reason; so does malformed JSON (may already pass).
- Change: `claude/secret_guard.py`.

### 7. Managed settings

- Test: `claude/test_managed_settings.py`: the deny list is exactly the rules in the table. The hook entry matches `Bash|Monitor|Read|Edit|Write|Grep`, has `timeout` and `onFailure: "block"`, and runs the installed path in exec form.
- Change: `claude/managed-settings.json`.

### 8. Mac profile: block `op` and strip secret variables

- Test: `claude/test_nono_profiles.py`, for `claude-code-local`: `op` is denied by command policy, `deny_vars` holds the decision 13 list, `case_insensitive_vars` is true.
- Change: `nono/profiles/claude-code-local.json`.
- Check: `nono profile validate` passes. In the sandbox `op --version` is refused and `foo_token=x claude` shows no `foo_token`. Claude logs in, and Rex, herdr and `mise` still work (`OSC7577_TOKEN` is stripped). If one breaks, stop and ask.

### 9. Linux profile: the same

- Before editing, on a server: check how Claude logs in. If it uses `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY`, stop and ask. Try the change in a copy of the profile: it validates, `claude` starts, `op` is refused if installed.
- Test: extend the cycle 8 test to both profiles.
- Change: `nono/profiles/claude-code-sandbox.json`.

### 10. Mac profile: block secret files

- Test: add to `test_nono_profiles.py`: file denies appear only under `platform_overrides.macos`, list the names marked for nono above, and exclude keys, `hosts.yml` and sample files.
- Change: `nono/profiles/claude-code-local.json`.
- Check: in a scratch project, `python3 -c 'open(".env")'` fails at the top and nested, `.env.example` opens, and `git status` and a commit work. Note what `docker compose config` and `mise` do in a project with `.env`.

### 11. Instructions and README

- Guard: no test.
- Change: a "Secrets" section in `agents/instructions.md`: never read secret files or run secret commands, do not work around a refusal, ask the user to run it externally, using `op run` or `op inject` if `op` is installed. A README section with `make test`, the install, check and removal commands, and what breaks.

Install, after reading the files:

```sh
# macOS
D="/Library/Application Support/ClaudeCode"
# Linux: D=/etc/claude-code
sudo install -d -m 755 "$D/managed-settings.d" /etc/claude-code
sudo install -o root -m 755 ~/dotfiles/claude/secret_guard.py /etc/claude-code/claude-secret-guard
sudo install -o root -m 644 ~/dotfiles/claude/managed-settings.json "$D/managed-settings.d/50-secret-guard.json"
# Remove (from a normal terminal, if the hook locks Claude up)
sudo rm "$D/managed-settings.d/50-secret-guard.json" /etc/claude-code/claude-secret-guard
```

## What changes for you

- `op` no longer runs inside Claude, including from `!`.
- On macOS, builds that read `~/.gradle/gradle.properties` or `~/.m2/settings.xml` fail inside Claude.
- Anything that reads a project `.env` fails there too: apps, tests, `docker compose`, and `mise` if it loads the file.
- Token variables are gone inside Claude, including `GH_TOKEN`, `GITHUB_TOKEN`, `MISE_GITHUB_TOKEN` and `HOMEBREW_GITHUB_API_TOKEN`. `gh` may stop authenticating and `mise` may hit GitHub rate limits.
- `claude-host` gets the rules and hook too, but not the nono blocks.

## Remaining risks

- A script can still call `security`, and on macOS Claude keeps access to the Keychain.
- On Linux, nono cannot block files inside allowed folders, so `.env` files are protected only by the rules and hook.
- A script that opens a file which nono does not deny (keys, `hosts.yml`, `.credentials.json`) can read it.
- A secret under an unlisted name, or pasted into a tracked file, is not detected. `~/.claude.json` is not denied; whether it can hold an API key is unverified.
- Sandboxed Claude can edit `agents/instructions.md`, and `claude/` if started in this repo. Read the files before installing them.

## Acceptance (user)

1. Run the install commands on the Mac and start `claude`. `/status` shows the managed settings file.
2. Ask it to read a `.env` file, and to run `op item list`. Both are refused, by the hook or a deny rule, and it suggests what to run yourself.
3. Ask it to run `ls -la .env` and `git rm --cached .env` in a scratch project. Note whether a deny rule refuses them although the hook allows them (decision 6).
4. On a server, after cycle 9: install, then repeat steps 1 to 3.

## Tests touched by user-visible text

None. The repo has no existing tests.

## Check results (macOS)

- Cycle 8: the profile validates and `claude` logs in inside it. `op` is refused, a `foo_token` variable is stripped, and `rex whoami` and `mise --version` work. herdr was not exercised.
- Cycle 10: in a scratch project, `.env` is denied at the top and nested, `.env.example` opens, and `git status` and a commit work. `docker compose config` with `env_file: .env` fails. `mise env` with `_.file = ".env"` is refused the read but exits 0.

## Check results (Mac, installed)

- Reading a secret file and `op item list` are both refused by the hook.
- `ls -la` on a secret file is refused by a deny rule, although the hook allows it, so decision 6 does not hold for `ls`. `git rm --cached` is allowed; it was not tried on a tracked file.
- `/status` was not checked. The refusals show the managed settings are loaded.

## Check results (Linux server)

- Cycle 9: under a trial copy of the final profile, git clone and fetch over SSH, a signed commit and a rebase work, `gh` stays signed in, and a `foo_token` variable is stripped. HTTPS remotes were not tried.

## Deviations

- Cycle 1: the hook moved from `/usr/local/libexec` to `/etc/claude-code/claude-secret-guard`, because the sandbox cannot read the former. Approved by the user. Decision 8 and the install commands are updated.
- Cycles 10 (`f48ac65`) and 11 (`380295a`) were done before cycle 9, which waited for a check of how Claude logs in on a Linux server (the normal OAuth login, per the user).
- Cycle 4 (`5a994b4`): the hook also skips git's `-C` and `-c` and kubectl's `-n`, `--namespace` and `--context` before matching, and strips more wrappers than the plan names.
- Cycle 6 (`84af8dd`): an unreadable command is also refused when it only mentions a secret file.
- Cycle 9 (`38adf21`): the profile was changed before being tried on a server. It was checked there afterwards (see Check results).
- Cycle 9 (`9a9636d`): the Linux profile no longer blocks `op`, only strips variables. Any `command_policies` entry on Linux stops programs outside `PATH` and writable folders running, which broke git on a server. Read in nono 0.84.0 source (`tool-sandbox/platform/linux.rs`). Approved by the user.
- After merge (`13882b8`): the Linux profile now grants read on `/etc/claude-code`. On a server, Claude Code could not list the settings folder (`EACCES`), and continuing would have run without the rules or hook. The plan assumed `/etc` was readable, which was checked only on the Mac; nono allows only named files in `/etc` on Linux. Not yet checked on the server.
