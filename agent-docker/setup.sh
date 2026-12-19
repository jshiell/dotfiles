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
