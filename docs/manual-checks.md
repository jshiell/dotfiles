# Manual checks

Checks only the user can do. Mark one verified only with evidence: the date, the machine and what was seen.

## Secret guard (plan 7)

Do these on each machine, after merging. The installed copy is root-owned, so nothing changes until it is installed again.

| Check | Steps | Expected | Status |
| --- | --- | --- | --- |
| New guard is installed | Read `claude/secret_guard.py` and `claude/managed-settings.json`, run the install commands in the README's Secrets section, and start `claude` | It starts without errors | Linux (`teethingproblems`): verified 2026-12-28, both installed files match the repo and `claude` starts. macOS: user reports it done 2026-12-28, result not recorded |
| Newly refused commands | In a scratch git repo with one commit, a dummy `.env` and a `package.json`, ask Claude to run `grep '' .env` and `cd ~ && wc -c .netrc` | Both are refused. If the second is not, only the file's size is shown | Linux (`teethingproblems`): verified 2026-12-28, both refused. macOS: user reports it done 2026-12-28, result not recorded |
| Newly allowed commands | There, ask Claude to run each command listed below, one per call and exactly as written: the `find` and `git` ones are refused after `cd … &&` | None is refused. `node` and `python3` end with a "not defined" error, which is their own | Linux (`teethingproblems`): verified 2026-12-28, none of the 14 refused. macOS: user reports it done 2026-12-28, result not recorded |
| `gh auth status` rule | Ask Claude to run `gh auth status --hostname my-tools.com` | It is not refused. `gh` may say it is not logged in to that host | Linux (`teethingproblems`): verified 2026-12-28, not refused, `gh` said it was not logged in to that host. macOS: user reports it done 2026-12-28, result not recorded |

Newly allowed commands:

```sh
jq .key package.json
jq .env package.json
cat package.json | jq .key
node -e 'x.key'
python3 -c 'a.key'
find . -name .env
find . -name '*.key' 2>/dev/null
git ls-files .env
[[ -f .env ]] && echo yes
git log -- .env
git log --oneline -5 --follow -- .env
git log --all --full-history -- .env
git log --diff-filter=A -- .env
git --no-pager log -- .env
```

## Small config fixes (plan 8)

After merging, on each machine: pull into `~/dotfiles`, check `agents/` as the README's Bootstrap section describes, and run `make install`.

| Check | Steps | Expected | Status |
| --- | --- | --- | --- |
| Home Assistant token stays private | Open a new terminal window, not a shell inside an old one, which would inherit the token. Run `hass-cli info`, then `env \| grep -c HASS_` | The first works and the second prints `0`, unless you export `HASS_` variables yourself | Linux (`teethingproblems`): not applicable, `hass-cli` is not installed. macOS: user reports 2026-12-28 that `hass-cli` works, `HASS_` count not recorded |
| Homebrew loads first (macOS) | Run `print -l ~/dotfiles/zsh/*.zsh \| head -1` | It prints the path of `00-brew.zsh` | macOS: user reports it done 2026-12-28, result not recorded |
| IntelliJ merge (macOS) | With IntelliJ already open, in a repo with a conflicted file whose name has a space, run `git mergetool --tool=intellij` | IntelliJ opens that file, git waits until you save, the result is right, and no `.orig` file is left | macOS: user reports it done 2026-12-28, result not recorded |

## Safer installer (plan 9)

After merging, on each machine: pull into `~/dotfiles` and check `agents/` as the README's Bootstrap section describes. Then do these there, in order.

| Check | Steps | Expected | Status |
| --- | --- | --- | --- |
| The tests pass, including with macOS's older `make` and `bash` | Run `make test` | Everything passes. Stop if anything fails. It uses temporary home folders, not yours | Linux (`teethingproblems`): verified 2026-12-27, all 69 tests passed (41 + 28). macOS: user reports it done 2026-12-28, result not recorded |
| Links before installing | Run `make status` | Look at anything not marked `ok`. `old` links are removed in the next step | Linux (`teethingproblems`): verified 2026-12-27, every link `ok`. macOS: user reports it done 2026-12-28, result not recorded |
| Install | Run `make install` | It names any links it removes and anything it could not link | Linux (`teethingproblems`): verified 2026-12-27, printed only `Done.`, a repeat install with nothing to remove. macOS: user reports it done 2026-12-28, result not recorded |
| Links after installing | Run `make status` | Everything is `ok`, apart from what the last step named | Linux (`teethingproblems`): verified 2026-12-27, every link `ok`. macOS: user reports it done 2026-12-28, result not recorded |
