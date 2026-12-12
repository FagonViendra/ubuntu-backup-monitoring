#!/usr/bin/env bash
# Chạy dịch vụ tạm, thử lại sau 30 giây nếu gặp mã 75.
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
export LC_ALL=C
tmp=$(mktemp -d /tmp/ulab-retry.XXXXXXXX)
tag=ulab-retry-${tmp##*.}
finish() {
    systemctl --user stop "$tag.service" 2>/dev/null || :
    rm -rf -- "$tmp"
}
trap finish EXIT
cp lab.sh extract.py "$tmp/"
export LAB_HOME="$tmp/lab"
bash "$tmp/lab.sh" init
svc=systemd/ulab-backup.service
opts=()
while IFS= read -r param; do
    opts+=("--property=$param")
done < <(grep -E '^(StartLimitIntervalSec|StartLimitBurst|RestartForceExitStatus|RestartSec|Type|UMask|NoNewPrivileges)=' "$svc")
printf '%s\n' "Transient unit parameters" "${opts[@]}"
exec 8>>"$LAB_HOME/.lock"
flock -s 8
systemd-run --user --no-block --quiet --collect --unit="$tag" "${opts[@]}" \
    --setenv="LAB_HOME=$LAB_HOME" /usr/bin/bash "$tmp/lab.sh" backup
for ((k=0; k<120; k++)); do
    if grep -q 'busy rc=75' "$LAB_HOME/events.log"; then break; fi
    sleep 0.2
done
grep 'busy rc=75' "$LAB_HOME/events.log"
flock -u 8
echo 'Read lock released'
for ((k=0; k<200; k++)); do
    if grep -q 'OK backup' "$LAB_HOME/events.log"; then break; fi
    sleep 0.5
done
grep 'OK backup' "$LAB_HOME/events.log"
[[ $(bash "$tmp/lab.sh" list | wc -l) == 1 ]]
bash "$tmp/lab.sh" verify "$(bash "$tmp/lab.sh" list)"
echo 'PASS service retried after lock conflict, exactly one valid backup'
