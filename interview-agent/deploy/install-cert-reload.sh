#!/usr/bin/env bash
# Install only the TLS maintenance job. No image rebuild or application restart.
set -euo pipefail

for dependency in docker openssl timeout systemctl; do
    command -v "$dependency" >/dev/null || { echo "Missing $dependency" >&2; exit 1; }
done
for container in interview-agent-nginx interview-agent-certbot; do
    if [[ $(docker inspect --format '{{.State.Running}}' "$container") != true ]]; then
        echo "$container must be running before installation" >&2
        exit 1
    fi
done

source_dir="$(cd "$(dirname "$0")/nginx" && pwd)"
unit=wenli-cert-reload
install -D -m 0755 "$source_dir/check-certificate.sh" /usr/local/libexec/wenli-cert-reload
for suffix in service timer; do
    file="$unit.$suffix"
    install -D -m 0644 "$source_dir/$file" "/etc/systemd/system/$file"
done

systemctl daemon-reload
systemctl enable --now "$unit.timer"
systemctl start "$unit.service"
systemctl is-active --quiet "$unit.timer"
# Apply the Compose restart policy to the existing renewal loop without recreating it.
docker update --restart unless-stopped interview-agent-certbot
systemctl list-timers --all "$unit.timer" --no-pager
