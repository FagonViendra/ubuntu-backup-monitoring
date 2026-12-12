#!/usr/bin/env bash
# Dùng hai timer một lần. Không cài đặt hoặc bật lịch thường trực.
set -euo pipefail
export LC_ALL=C
cd -- "$(dirname -- "$0")"
umask 077
systemd-analyze --user verify systemd/ulab-{backup,monitor}.{service,timer}
echo 'PASS systemd-analyze --user verify (4 units)'
systemd-analyze calendar --iterations=2 '*-*-* 02:00:00'
systemctl --user show-environment >/dev/null
tmp=$(mktemp -d /tmp/ulab-timer.XXXXXXXX)
tag=ulab-once-${tmp##*.}
finish() {
    local task
    for task in backup monitor; do
        systemctl --user stop "$tag-$task.timer" "$tag-$task.service" 2>/dev/null || :
    done
    rm -rf -- "$tmp"
}
trap finish EXIT
cp lab.sh extract.py "$tmp/"
export LAB_HOME="$tmp/lab"
bash "$tmp/lab.sh" init
for task in backup monitor; do
    echo "Scheduling $task after 2s"
    date -u +%FT%TZ
    systemd-run --user --quiet --collect --unit="$tag-$task" --on-active=2s \
        --timer-property=AccuracySec=100ms --timer-property=RemainAfterElapse=no \
        --setenv="LAB_HOME=$LAB_HOME" /usr/bin/bash "$tmp/lab.sh" "$task"
    for ((k=0; k<180; k++)); do
        if grep -Eq "(OK|WARN|ERROR) $task " "$LAB_HOME/events.log"; then break; fi
        sleep 0.25
    done
    grep -E "(OK|WARN|ERROR) $task " "$LAB_HOME/events.log"
    grep -q "OK $task " "$LAB_HOME/events.log"
done
id=$(bash "$tmp/lab.sh" list)
bash "$tmp/lab.sh" restore "$id" recovered
diff -qr "$LAB_HOME/source" "$LAB_HOME/recovered/recovered"
echo 'PASS transient timers, restore and diff'
