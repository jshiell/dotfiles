# Plan 2: Docker for sandboxed Claude sessions

Status: approved 2026-12-19.

## Problem

Ask: let Claude sessions running under nono use Docker, e.g. to test against a PostgreSQL image, without giving them a way out of the sandbox.

A Docker daemon runs outside nono, so whoever reaches its socket gets the daemon's file access. `/run/docker.sock` is root. A rootless daemon running as `jsh` could still mount `/home/jsh`. So the daemon needs its own unprivileged user.

## Findings

Checked on this machine or in Docker's source and docs:
- Docker 29.10.2 and its rootless package are installed. `uidmap` and `slirp4netns` are not, but are available from Ubuntu. AppArmor already has profiles for `rootlesskit` and `slirp4netns`.
- Docker does not support rootless mode as a system service with `User=`. It must be a user service with lingering enabled.
- `useradd` allocates subordinate IDs for ordinary users, not for `--system` ones.
- The daemon gives its socket mode 0660 and the group set in its config. In rootless mode the daemon user's primary group appears as `root`, so the group must be `root`. The default, `docker`, would leave `jsh` unable to connect.
- `ip` sets the default publish address for the default network only. Compose creates its own networks, which need `default-network-opts`. `dockerd --validate` accepts the config below.
- Rootless containers get no AppArmor confinement.
- `/home/jsh` is 750 and `/run/user/1000` is 700, so another user cannot read them.
- nono, tested with a stand-in socket and the live profile:
  - Granting the socket's folder keeps working when the daemon restarts. The sandbox cannot delete the socket or create files there.
  - Claude still starts if the folder does not exist, but then has no Docker access until it is restarted.
  - Compose and Buildx are invisible unless `/usr/libexec/docker/cli-plugins` is readable.
  - Buildx fails without a writable config folder. `~/.claude/tmp/docker` works.
  - `/run/docker.sock` stays blocked.
  - A symlink in the granted folder pointing at an ungranted socket is blocked.
  - 60 of 60 rapid connections succeeded on nono 0.84.0.
  - nono refuses to start from `~/dotfiles` or `~/dotfiles/zsh`, but a session started in `~/dotfiles/docs` or `~/dotfiles/nono` can write there.
- nono checks a socket's path and then lets the original call continue, so a path swapped in between can get past the check (nono's documentation; not tested here).
- Since Docker 29.5, `--net=host` in rootless mode shares the real host network.
- This machine uses `claude-code-sandbox` (set in `~/.zshrc.local`). `claude-code-local` is separate and unchanged.

Unverified until the acceptance checks run: the real daemon under the new user, the socket's final ownership, the 127.0.0.1 default in rootless mode, and Testcontainers.

## Decisions

1. **User `agentdocker`**: no login shell, no password, home 0700. An ordinary user, so it gets subordinate IDs.
2. **Socket at `/srv/agent-docker/docker.sock`**, in a 0750 folder. `jsh` joins the `agentdocker` group. Outside `/run`, because rootless Docker replaces `/run` with a private copy.
3. **Grant the folder, not the socket**, so a session can start before the daemon does.
4. **Network helper `slirp4netns`**: mature, and Docker's choice when installed. Without it Docker uses the newer built-in `gvisor-tap-vsock`.
5. **Ports default to 127.0.0.1.** This is a default, not a limit: an agent can still ask for `0.0.0.0` or use `--net=host`. UFW would be the control for that, and is still outstanding.
6. **The profile sets `DOCKER_HOST`**, so only sandboxed Claude sessions are redirected. No shell-wide change.
7. **Disable the root daemon and take `jsh` out of `docker`** in the same activation, so one reboot covers both. It had no containers, images or volumes when checked.
8. **The setup script lives in this repo, but root never runs the repo copy.** A session started in a subfolder of the repo can edit files there. The user copies the script to a root-owned path, reads that copy, and runs that copy.
9. **No memory or disk cap for now.** Containers share the VM's 11 GB of RAM and 70 GB of free disk. Add a cap if it becomes a problem.
10. **opencode is not included.** It uses a different profile.
11. **The nono socket race is accepted as a documented risk.** It exists today without Docker, so it does not block this plan.

## What agents can and cannot do

- Can: run, build and delete containers, pull any image, and reach published ports on 127.0.0.1.
- Cannot: mount project folders or anything else private to `jsh`. Compose files that mount source or init scripts need `docker cp` or a built image.
- Shared: every session uses one daemon and can see or remove another's containers.
- **Remaining risk:** an agent effectively controls the `agentdocker` account and can run code as it outside nono, including after a reboot. That account has no sudo and cannot read `/home/jsh`. It can read world-readable files, and with `--net=host` it shares the VM's real network, including services on 127.0.0.1 and ports opened to the LAN.
- **Socket race:** an agent that won the race described in Findings might reach another of `jsh`'s sockets and run code as `jsh`. Controlling the socket folder gives it another way to try.
- **If tampering is suspected:** remove the account (see Rollback) and set it up again. Re-running the script is not enough.
- **Never use an unsandboxed `docker` against this socket.** The daemon is not trusted.

## Cycles (one commit each)

No test suite exists, so each cycle names its check.

0. **Commit this plan.**

1. **Add the setup script.** File: `agent-docker/setup.sh` (executable). Inert until run.
   Check: `bash -n` passes, and `shellcheck` if it is installed (it was not when drafted); running it without root exits 1 and changes nothing.

```bash
#!/usr/bin/env bash
# Rootless Docker under its own user, for sandboxed agents. Safe to re-run,
# but that does not undo tampering with the account: remove and recreate it instead.
set -euo pipefail

daemon_user=agentdocker
socket_dir=/srv/agent-docker
client_user=${SUDO_USER:-}

if [[ $EUID -ne 0 || -z $client_user || $client_user == root ]]; then
    echo "Run this with sudo from your own account" >&2
    exit 1
fi

apt-get install -y --no-upgrade uidmap slirp4netns dbus-user-session docker-ce-rootless-extras

# The root daemon may be what loads this today, and it will be disabled.
echo nf_tables > /etc/modules-load.d/agent-docker.conf
modprobe nf_tables

if ! id "$daemon_user" &>/dev/null; then
    useradd --create-home --shell /usr/sbin/nologin "$daemon_user"
fi
for subid_file in /etc/subuid /etc/subgid; do
    grep -q "^$daemon_user:" "$subid_file" || {
        echo "$daemon_user has no range in $subid_file" >&2
        exit 1
    }
done

daemon_home=$(getent passwd "$daemon_user" | cut -d: -f6)
daemon_uid=$(id -u "$daemon_user")
chmod 0700 "$daemon_home"
gpasswd -a "$client_user" "$daemon_user"
install -d -o "$daemon_user" -g "$daemon_user" -m 0750 "$socket_dir"

as_daemon_user() {
    (cd / && sudo -u "$daemon_user" env HOME="$daemon_home" \
        XDG_RUNTIME_DIR="/run/user/$daemon_uid" "$@")
}

as_daemon_user mkdir -p "$daemon_home/.config/docker" "$daemon_home/.config/systemd/user"

# "root" here is the daemon user's own group, as seen inside its user namespace.
as_daemon_user tee "$daemon_home/.config/docker/daemon.json" >/dev/null <<EOF
{
  "hosts": ["unix://$socket_dir/docker.sock"],
  "group": "root",
  "ip": "127.0.0.1",
  "default-network-opts": {
    "bridge": { "com.docker.network.bridge.host_binding_ipv4": "127.0.0.1" }
  }
}
EOF

# Same service settings as dockerd-rootless-setuptool.sh, whose install step needs the default socket.
as_daemon_user tee "$daemon_home/.config/systemd/user/docker.service" >/dev/null <<'EOF'
[Unit]
Description=Rootless Docker for sandboxed agents
Requires=dbus.socket
StartLimitBurst=3
StartLimitIntervalSec=60s

[Service]
Environment=PATH=/usr/bin:/sbin:/usr/sbin
ExecStart=/usr/bin/dockerd-rootless.sh
ExecReload=/bin/kill -s HUP $MAINPID
TimeoutSec=0
RestartSec=2
Restart=always
LimitNOFILE=infinity
LimitNPROC=infinity
LimitCORE=infinity
TasksMax=infinity
Delegate=yes
Type=notify
NotifyAccess=all
KillMode=mixed

[Install]
WantedBy=default.target
EOF

loginctl enable-linger "$daemon_user"
systemctl start "user@$daemon_uid.service"
as_daemon_user dockerd-rootless-setuptool.sh check
as_daemon_user systemctl --user daemon-reload
as_daemon_user systemctl --user enable docker.service
as_daemon_user systemctl --user restart docker.service

socket=$socket_dir/docker.sock
[[ $(stat -c '%U:%G %a' "$socket") == "$daemon_user:$daemon_user 660" ]] || {
    echo "Unexpected owner or mode on $socket" >&2
    exit 1
}
# sudo picks up the new group now, so this proves access before the reboot.
security=$(sudo -u "$client_user" docker -H "unix://$socket" info --format '{{json .SecurityOptions}}')
[[ $security == *name=rootless* ]] || {
    echo "The daemon on $socket is not rootless" >&2
    exit 1
}
echo "Done. Reboot so that running sessions pick up the new group."
```

2. **Let the sandbox use it.** File: `nono/profiles/claude-code-sandbox.json`. Takes effect at the next Claude start; harmless before activation.
   - `filesystem.unix_socket_dir`: add `/srv/agent-docker`
   - `filesystem.read`: add `/usr/libexec/docker/cli-plugins`
   - `environment.set_vars`: `DOCKER_HOST=unix:///srv/agent-docker/docker.sock` and `DOCKER_CONFIG=$HOME/.claude/tmp/docker`

   Check: `nono profile validate` passes. In a sandbox, `docker compose version` works, `/run/docker.sock` and `~/.ssh/id_ed25519` are still blocked, and a signed commit still works. `TMPDIR` and `CLAUDE_CODE_TMPDIR` are the same as before the change.

3. **Document it.** File: `README.md`. Setup, the mount limitation, cleanup with `docker system prune`, restart and log commands, restarting the daemon after Docker upgrades (package upgrades will not do it), and the tampering and unsandboxed-`docker` warnings. Also that `docker login` in a sandbox stores credentials where every Claude session can read them.

## Activation (user, after cycle 2)

Copy the script, then read the copy:

```
sudo install -o root -g root -m 0700 ~/dotfiles/agent-docker/setup.sh /root/agent-docker-setup.sh
sudo less /root/agent-docker-setup.sh
```

If it matches this plan, run it. Each step only runs if the one before it succeeded:

```
sudo /root/agent-docker-setup.sh &&
sudo systemctl disable --now docker.socket docker.service containerd.service &&
sudo gpasswd -d jsh docker &&
sudo reboot
```

## Acceptance checks (after the reboot)

From a sandboxed session, unless stated:
- `docker info` works before anyone starts the daemon by hand.
- `id` shows `agentdocker` and not `docker`. `docker info` reports rootless and the `systemd` cgroup driver.
- A `postgres` container with `-p 5432` answers a query through its published port, and `ss -ltn` shows that port on 127.0.0.1 only. Same for a Compose file.
- `docker build` works on a small Dockerfile.
- With one already-pulled image: mounting and reading `/etc/hostname` succeeds (control). Listing a mounted `/home/jsh` fails with "permission denied". With `/` mounted at `/host`, `ls /host/home/jsh` and `cat /host/etc/shadow` fail the same way.
- 40 rapid Docker API calls all succeed.
- With the daemon stopped, `docker.sock` replaced by a symlink to `/run/user/1000/bus` is refused. The user makes the swap with sudo, then removes the link and starts the daemon.
- Stopping and starting the daemon does not require restarting Claude.
- A minimal Testcontainers run passes. If not, record it under Deviations and decide then.

Everything the checks create is removed afterwards.

## Rollback

Revert cycle 2, then:

```
sudo loginctl disable-linger agentdocker
sudo systemctl stop user@$(id -u agentdocker).service
sudo gpasswd -d jsh agentdocker
sudo systemctl enable --now containerd.service docker.socket docker.service
```

Full removal, which also deletes its images and volumes. Run it after the first three commands above:

```
sudo userdel -r agentdocker
sudo rm -rf /srv/agent-docker /etc/modules-load.d/agent-docker.conf /root/agent-docker-setup.sh
```

Returning `jsh` to the `docker` group is a separate choice, since it restores root-equivalent access.

## Tests touched by user-visible text

None.

## Deviations
