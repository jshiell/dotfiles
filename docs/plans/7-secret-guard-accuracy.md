# Plan 7: Make the secret guard more accurate

Status: approved 2026-12-27, reviewed twice.

## Problem

`claude/secret_guard.py` lets through some ordinary commands that print secrets, and refuses some harmless ones. Each case below was run against the current guard as a string, without executing it. `⏎` is a line break.

Allowed, but should be refused:

| Command | Cause |
| --- | --- |
| `gh auth \⏎ token`, `aws configure get \⏎ aws_secret_access_key` | A continued line is read as two commands |
| `grep '' .env`, `grep ';' .env` | An empty or separator-only quoted argument is taken for a separator (`secret_guard.py:207`), so `.env` becomes the next command's name, which is never checked (`:318`) |
| `git show HEAD:.env`, `scp host:.env /tmp`, `docker run -v ~/.aws:/root/.aws x` | `is_secret_word` (`:251`) looks after `=` and `@`, not around `:` |
| `git --no-pager credential fill`, `aws --profile x configure get aws_secret_access_key`, `gcloud --project x auth print-access-token` | `GLOBAL_OPTIONS` (`:100`) knows only two tools, and only options written as `-n value` |
| `kubectl get -n prod secret db`, `kubectl get pods,secrets`, `kubectl get pod/web secret/db` | Only a `secret` straight after `get` is seen (`normalise`, `:239`) |
| `cd ~ && cat .netrc`, `cd ~ && echo $(cat .netrc)` | `cd` is not followed; every path is resolved against the call's `cwd` |

Refused, but harmless:

| Command | Cause |
| --- | --- |
| `jq .key package.json`, `cat package.json \| jq .key` | The filter is taken for a file name |
| `node -e 'x.key'`, `python3 -c 'a.key'` | Inline code is taken for a file name |
| `find . -name .env`, `git log -- .env`, `git ls-files .env`, `[[ -f .env ]] && echo yes` | Not in `HARMLESS_COMMANDS` (`:83`), though they show no contents |
| `gh auth status --hostname my-tools.com` | The rule `gh auth status *-t*` matches `-t` inside a word (`:67`, and `managed-settings.json`) |

All the changes below were tried together in a throwaway copy. Every command in this plan came out as listed, and the 26 existing tests passed. The spike is not to be copied in; the cycles rebuild it test-first.

## Decisions

Approved as recommended.

1. **The guard stays a check against ordinary mistakes, not a shell parser** (plan 6, decision 15). Only forms someone would plausibly type are covered.
2. **`find`, `git log` and `git ls-files` may name a secret only when they are the whole call.** Otherwise `find . -name .env | xargs cat` and `cat $(git ls-files '*.key')` would get through. `find` is still refused with `-exec`, `-execdir`, `-ok`, `-okdir` or `-files0-from`.
3. **`git log` must also use only options on a short list** that shows no patch: `--`, `-s`, `-<n>`, `-n<n>`, `--oneline`, `--stat`, `--follow`, `--all`, `--name-only`, `--name-status`, `--full-history`, `--graph`, `--decorate`, `--reverse`, `--no-patch`, and `--format=`, `--pretty=`, `--since=`, `--until=`, `--author=`, `--max-count=`, `--diff-filter=`. An unknown option is refused, so `-p`, `-U3` and `-L` stay blocked.
4. **`git status .env` stays refused**, because `git status -v` shows staged contents. Not taken: a second option list, for little gain.
5. **For `jq`, the first plain argument is the filter and is not checked; all others are.** With `-f` (also combined, as in `-nrf`) or `--from-file`, everything is checked. `jq --arg a b .key f` is still refused.
6. **`yq` stays as it is.** It reads its first argument as a file if one of that name exists, so `yq .env config.yml` can open `.env`. The cost is that `yq .server.key f.yml` stays refused. `gh api x --jq .key` also stays refused: not worth another special case.
7. **Inline code after `node -e`/`-p`, `python -c`, `ruby -e` and `perl -e` is not checked**, but only when nothing except options comes before it. So `python3 app.py -c .env` stays refused. Later arguments are still checked.
8. **`cd` and `pushd` are followed, and every word is checked against every folder visited so far**, including words inside `$(...)` and `sh -c`. That way a `cd` in a subshell cannot hide a later file. The cost is an occasional extra refusal, such as reading `/work/.npmrc` after visiting the home folder.
9. **The `gh` rule becomes two:** `gh auth status -t*` and `gh auth status * -t*`, in the guard, `managed-settings.json` and `secret_cases.py`.
10. **Leave `env` and `printenv` allowed.** Both Claude nono profiles already strip secret variables (plan 6, decision 13), and Claude uses `env` to debug. `claude-host` is not covered by that. Alternative: refuse them everywhere, at the cost of that debugging.
11. **Leave recursive searches (`grep -r TOKEN .`) allowed.** They can read `.env`, but refusing them would block everyday work.
12. **Leave comments (`# cat .env`) refused.** Whether `#` starts a comment depends on the shell's options, and guessing wrong would open a hole.
13. **Leave a project's own `.npmrc` readable**, as plan 6 lists only the one in the home folder.

## Options that take a separate value

Used from cycle 4. `git`, `aws` and `gcloud` options come from the tools' source or docs, as read by the reviewer. A missing one means a secret command can be missed.

- `git`: `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--config-env`, `--attr-source`
- `aws`: `--profile`, `--region`, `--output`, `--endpoint-url`, `--query`, `--color`, `--ca-bundle`, `--cli-read-timeout`, `--cli-connect-timeout`, `--cli-binary-format`, `--cli-error-format`
- `gcloud`: `--project`, `--account`, `--configuration`, `--format`, `--verbosity`, `--impersonate-service-account`, `--billing-project`, `--flags-file`, `--flatten`, `--access-token-file`, `--trace-token`
- `kubectl`: `-n`, `--namespace`, `--context`, `--cluster`, `--user`, `-l`, `--selector`, `-o`, `--output`. This list can stay short: a missing option only causes an extra refusal, when its value is `secret` or `secrets` (cycle 5).

## Cycles (one commit each, suite green at every commit)

Tests go in `claude/test_secret_guard.py`, in `SecretCommandTest`. Changes are in `claude/secret_guard.py`. Exceptions are stated. "Red" rows fail before the cycle; "guard" rows pass before and after.

### 0. Commit this plan

### 1. Continued lines are one command

- Red, refused: `gh auth \⏎ token`, `kubectl -n prod \⏎ get secret db`, `aws configure get \⏎ aws_secret_access_key`, `# note \⏎op read x`.
- Guard, allowed: `git rm --cached \⏎ .env`, `ls -la \⏎ .env`, `ls # note \⏎ls`.
- Guard, refused: `# note \⏎cat .env`.
- Change: after here-documents are taken out, join a line ending in an unescaped backslash to the next. On a line with a comment, drop the backslash but do not join, because the shell runs the next line on its own.

### 2. Quoted separators no longer hide a file

- Red, refused: `grep '' .env`, `grep ';' .env`.
- Guard, allowed: `grep '' notes.txt`, `git commit --allow-empty -m ''`.
- Change: an empty token is an argument, not a separator, and a command's first word is checked too.

### 3. Paths around a colon are checked

- Red, refused: `git show HEAD:.env`, `scp host:.env /tmp`, `docker run -v ~/.aws:/root/.aws x`, `docker run --volume=.env:/x y`.
- Guard, allowed: `git commit -m 'docs: ignore .env files'`, `git commit -m '.env: document the variables'`, `git commit -m '~/.npmrc: explain the token'`, `docker run -p 80:80 x`, `curl https://example.com/a`, `git add -- . ':!.env'`.
- Change: `is_secret_word` also tries every part between colons, for a word, or its part after `=` or `@`, that contains no spaces. Text with spaces is prose, such as a commit message.

### 4. Options before the subcommand are skipped

- Red, refused: `git --no-pager credential fill`, `git --no-pager config --get-all credential.helper`, `aws --profile x configure get aws_secret_access_key`, `aws --region=eu configure export-credentials`, `gcloud --project x auth print-access-token`, `gcloud --impersonate-service-account sa@x auth print-access-token`, `kubectl --namespace=prod get secret db`.
- Guard, allowed: `git --no-pager log`, `aws --profile x configure get region`.
- Change: replace `GLOBAL_OPTIONS` with the table above. Any other leading option is skipped alone.

### 5. `kubectl get` is checked for secrets anywhere

- Red, refused: `kubectl get -n prod secret db`, `kubectl get -o yaml secret/db`, `kubectl get pods,secrets`, `kubectl get secrets,pods`, `kubectl get secrets/db -o yaml`, `kubectl get pod/web secret/db -o yaml`, `kubectl get --sort-by .metadata.name secrets -o yaml`, `kubectl -v 6 get secret db`.
- Guard, allowed: `kubectl get pods -n prod`, `kubectl get pods -n secrets`, `kubectl get pods -l app=secret`.
- Change: with options and their values removed, refuse if any word after `get` is `secret` or `secrets`, once split on `,` and cut at `/` or `.`.

### 6. `cd` is followed

- Red, refused: `cd ~ && cat .netrc`, `cd $HOME; cat .netrc`, `cd && cat .netrc`, `cd ~/.config/gh && cat hosts.yml`, `cd ~ && echo $(cat .netrc)`, `cd ~ && (cd /tmp); cat .netrc`, `cd ~ && (cd /tmp); sh -c 'cat .netrc'`.
- Guard, refused: `cd ~/.aws && cat credentials`.
- Guard, allowed: `cd /work && ls`, `cd - && ls`, `cd ~ && cat .zshrc`.
- Change: keep the list of folders visited, check each word against all of them, and pass the list into the checks of `sh -c` and `$(...)`. `$(...)` is checked once, after the commands.

### 7. The `gh auth status` rule is exact

- Red, allowed: `gh auth status --hostname my-tools.com`.
- Red: in `claude/secret_cases.py`, replace the old row with one for each new rule (decision 9), with examples `gh auth status -t` and `gh auth status --hostname github.com -t`. `test_denies_exactly_the_listed_secrets` then fails until the settings change.
- Change: the rule in `claude/secret_guard.py` and `claude/managed-settings.json`.

### 8. Spike: do the deny rules refuse these anyway?

- No test: throwaway, only the findings are committed, to this plan. Needs the user. It depends on no other cycle, so run it any time before cycle 9, ideally right after approval.
- Managed `Read` rules may refuse commands that name a denied file, as plan 6 saw with `ls -la` on a secret file. If so, allowing them in the guard gains nothing.
- Setup: in a new scratch git repo, commit a dummy `x.probe` and a `package.json`, and set `{"permissions": {"deny": ["Read(//**/*.probe)"]}}` in `.claude/settings.json`. Start `claude` there in the default permission mode, not auto mode, whose own check can also refuse.
- Control: ask it to run `cat x.probe`. This must be refused; if it runs, the rule is not loaded, so stop and fix the setup. Then try `ls -la x.probe`, to compare with plan 6.
- Steps: ask it to run `find . -name x.probe`, `git log -- x.probe`, `git ls-files x.probe`, `[[ -f x.probe ]]`, `jq .probe package.json`, `node -e 'x.probe'` and `python3 -c 'a.probe'`. The guard does not know that name. Count only a refusal that names a deny rule, not a permission prompt, a command error or Claude declining.
- Result (run by the user, 2026-12-27, `--permission-mode manual`): only `cat x.probe` and `ls -la x.probe` were denied. The other seven ran, so cycles 9 to 12 stay as planned.
- Drop from cycles 9 to 12 each command that is refused, and record it under Deviations. If that leaves nothing in cycle 11 that uses the whole-call check, the check moves to cycle 12.

### 9. A `jq` filter is not a file name

- Red, allowed: `jq .key package.json`, `jq .env package.json`, `cat package.json | jq .key`.
- Guard, refused: `jq . .env`, `jq -R '' .env`, `jq -f prog.jq .env`, `jq -nrf .env`, `jq -n --rawfile x .env '$x'`, `yq .env config.yml`. (`jq -R '' .env` is allowed today and refused from cycle 2.)
- Change: decision 5.

### 10. Inline code is not a file name

- Red, allowed: `node -e 'x.key'`, `python3 -c 'a.key'`.
- Guard, refused: `node -e 'x.key' .env`, `python3 app.py -c .env`, `node server.js -p server.key`, `ruby tool.rb -e .env`, `perl -pe 's/a/b/' .env`.
- Change: decision 7.

### 11. `find`, `git ls-files` and `[[` may name a secret

- Red, allowed: `find . -name .env`, `find . -name '*.key' 2>/dev/null`, `git ls-files .env`, `[[ -f .env ]] && echo yes`.
- Guard, refused: `find . -name .env -exec cat {} +`, `find . -name .env | xargs cat`, `cat $(find . -name .env)`, `find . -name .env; cat .env`, `git ls-files .env | xargs cat`, `cat $(git ls-files '*.key')`, `[[ -f .env ]] && cat .env`, `git status -v .env`.
- Change: a whole-call check (decision 2), and `[[` in `HARMLESS_COMMANDS`.

### 12. `git log` may name a secret

- Red, allowed: `git log -- .env`, `git log --oneline -5 --follow -- .env`, `git log --all --full-history -- .env`, `git log --diff-filter=A -- .env`, `git --no-pager log -- .env`.
- Guard, refused: `git log -p -- .env`, `git log -s -p -- .env`, `git log -U3 -- .env`, `git diff .env`.
- Change: decision 3.

### 13. Manual checks

- Guard: no test.
- Change: create `docs/manual-checks.md` with the steps under Acceptance. The README already says to install again after either file changes, so it needs no edit.

## Remaining risks

- An option missing from the `git`, `aws` or `gcloud` table hides the subcommand after it.
- A script quoted for another machine or container is taken for prose, so `ssh host 'cat .env'` and `docker exec web sh -c 'cat .env'` are allowed, as today.
- `ls .env | xargs cat` is allowed, as today.
- A quoted `#` on a continued line stops the join, so a secret command split across that break can be missed, as today.
- Some harmless commands are newly refused. All are rare:
  - `*.key)` on its own line in a `case` (cycle 2).
  - `git commit -m docs:.env`, a message with a colon and no spaces (cycle 3).
  - `kubectl get ns secrets`, where a resource is itself called `secret` or `secrets`, and `kubectl exec r -- redis-cli get secret`, where `get` belongs to another command (cycle 5).

## Acceptance (user)

The installed copy is root-owned, so nothing changes until you install it. After merging, on each machine:

1. Read both files, then run the install commands in the README's Secrets section and start `claude`.
2. In a scratch project with a dummy `.env`, ask it to run `grep '' .env` and `cd ~ && wc -c .netrc`. Both should be refused. If the second is not, only the file's size is shown.
3. Ask it to run the "Red, allowed" commands kept in cycles 9 to 12. All should run.

## Tests touched by user-visible text

None. The refusal wording is unchanged. `test_denies_exactly_the_listed_secrets` in `claude/test_managed_settings.py` pins the rule list and follows `secret_cases.py` in cycle 7.

## Deviations
