# Manual checks

Checks only the user can do. Mark one verified only with evidence: the date, the machine and what was seen.

## Secret guard (plan 7)

Do these on each machine, after merging. The installed copy is root-owned, so nothing changes until it is installed again.

| Check | Steps | Expected | Status |
| --- | --- | --- | --- |
| New guard is installed | Read `claude/secret_guard.py` and `claude/managed-settings.json`, run the install commands in the README's Secrets section, and start `claude` | It starts without errors | Not verified |
| Newly refused commands | In a scratch git repo with one commit, a dummy `.env` and a `package.json`, ask Claude to run `grep '' .env` and `cd ~ && wc -c .netrc` | Both are refused. If the second is not, only the file's size is shown | Not verified |
| Newly allowed commands | There, ask Claude to run each command listed below, one per call | None is refused. `node` and `python3` end with a "not defined" error, which is their own | Not verified |
| `gh auth status` rule | Ask Claude to run `gh auth status --hostname my-tools.com` | It is not refused. `gh` may say it is not logged in to that host | Not verified |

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
