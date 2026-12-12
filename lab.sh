#!/usr/bin/env bash
# Ubuntu 24.04 LTS. Kho do người dùng hiện tại quản lý, không cần sudo.
set -Eeuo pipefail
umask 077
export LC_ALL=C
unset TAR_OPTIONS GZIP
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=${LAB_HOME:-"$HOME/ubuntu-lab-data"}
source_dir="$root/source"
repo="$root/repo"
recover="$root/recovered"
action=${1:-help}
id_re='^snap-[0-9]{8}T[0-9]{15}Z$'
stage=
log() {
    printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$root/events.log"
}
fail() { local n=$1; shift; log "ERROR $action $* rc=$n" >&2; exit "$n"; }
cleanup() {
    # Chỉ xóa thư mục tạm do lần chạy hiện tại tạo ra.
    if [[ -n "$stage" && ( "$stage" == "$repo"/.new.* || "$stage" == "$recover"/.new.* ) ]]; then
        rm -rf -- "$stage"
    fi
}
usage() {
    echo 'bash lab.sh init | backup | list | verify ID | restore ID NAME | monitor'
    echo 'LAB_HOME defaults to ~/ubuntu-lab-data. Commands use only the dedicated lab.'
}
case "$action" in
    help|-h|--help) usage; exit 0 ;;
    init|list|backup|monitor) [[ $# == 1 ]] || { usage; exit 64; } ;;
    verify) [[ $# == 2 ]] || { usage; exit 64; } ;;
    restore) [[ $# == 3 ]] || { usage; exit 64; } ;;
    *) usage; exit 64 ;;
esac
[[ "$root" = /* && "$root" != / && "$root" != "$HOME" && ! -L "$root" ]] || exit 64
if [[ "$action" = init ]]; then
    # mkdir thất bại nếu đường dẫn đã có, tránh ghi đè dữ liệu.
    mkdir -m 700 -- "$root" || exit 64
    mkdir -p -- "$source_dir/etc" "$source_dir/srv/site" "$repo" "$recover"
    printf 'port=8080\nmode=lab\n' > "$source_dir/etc/site.conf"
    cp -L -- /etc/os-release "$source_dir/etc/os-release"
    printf 'Ubuntu Linux\n' > "$source_dir/srv/site/index.html"
    printf 'Bản thử nghiệm của nhóm.\n' > "$source_dir/srv/site/ghi chú.txt"
    printf 'version=1\n' > "$source_dir/.version"
    printf 'ubuntu-lab-v1\n' > "$root/.lab"
    log 'OK init files=5'
    exit 0
fi
[[ -d "$root" && -O "$root" && -f "$root/.lab" && ! -L "$root/.lab" &&
   $(<"$root/.lab") = ubuntu-lab-v1 && -d "$repo" && ! -L "$repo" &&
   -d "$recover" && ! -L "$recover" && ! -L "$root/events.log" && ! -L "$root/.lock" ]] ||
   { echo 'Invalid lab. Use bash lab.sh init in a new location.' >&2; exit 64; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'rc=$?; trap - ERR; log "ERROR $action line=$LINENO rc=$rc" >&2 || true; exit "$rc"' ERR
exec 9>>"$root/.lock"
if [[ "$action" = backup ]]; then
    flock -n 9 || fail 75 busy
else
    flock -s -w 10 9 || fail 75 busy
fi

# LC_ALL=C và dấu giờ UTC độ dài cố định cho phép sắp theo tên.
scan() {
    points=()
    local p
    for p in "$repo"/snap-*; do
        if [[ -d "$p" && ! -L "$p" && ${p##*/} =~ $id_re ]]; then
            points+=("${p##*/}")
        fi
    done
}
valid() (
    # Chỉ đọc đúng một tên tệp trong thư mục sao lưu.
    cd -- "$1" || exit 1
    [[ -f data.tar.gz && ! -L data.tar.gz && -f SHA256SUMS && ! -L SHA256SUMS ]] || exit 1
    [[ $(stat -c %s SHA256SUMS) = 78 ]] || exit 1
    grep -Eq '^[0-9a-f]{64}  data\.tar\.gz$' SHA256SUMS || exit 1
    sha256sum --check --status SHA256SUMS
)
limit() {
    [[ $2 =~ ^(0|[1-9][0-9]{0,6})$ ]] && (( $2 >= $3 && $2 <= $4 )) || fail 64 "invalid_$1"
}
backup() {
    local keep=${KEEP:-7} reserve=${RESERVE_MIB:-16} bad first id size avail p i old
    limit KEEP "$keep" 1 365
    limit RESERVE_MIB "$reserve" 0 1000000
    [[ -d "$source_dir" && ! -L "$source_dir" ]] || fail 1 missing_source
    bad=$(find "$source_dir" ! -type d ! -type f -print -quit)
    [[ -z "$bad" ]] || fail 1 unsupported_entry
    first=$(find "$source_dir" -type f -print -quit)
    [[ -n "$first" ]] || fail 1 empty_source
    size=$(du -sb --count-links -- "$source_dir" | cut -f1)
    avail=$(df -B1 --output=avail -- "$repo" | awk 'NR==2 {print $1}')
    (( avail >= size + reserve * 1048576 )) || fail 1 low_space
    id=$(date -u +snap-%Y%m%dT%H%M%S%NZ)
    scan
    if (( ${#points[@]} )); then
        [[ "$id" > "${points[-1]}" ]] || fail 1 clock_order
    fi
    stage=$(mktemp -d "$repo/.new.XXXXXXXX")
    tar -czf "$stage/data.tar.gz" --sort=name --hard-dereference -C "$source_dir" .
    tar -tzf "$stage/data.tar.gz" >/dev/null
    (cd -- "$stage" && sha256sum data.tar.gz > SHA256SUMS)
    valid "$stage" || fail 3 checksum
    mv -T -- "$stage" "$repo/$id"
    stage=
    log "OK backup id=$id bytes=$(stat -c %s "$repo/$id/data.tar.gz")"
    # Chỉ quay vòng sau khi đã công bố thành công. Không xóa tệp lạ.
    scan
    for ((i=0; i < ${#points[@]} - keep; i++)); do
        old=${points[i]}
        p="$repo/$old"
        if [[ $(find "$p" -mindepth 1 -maxdepth 1 -printf x) != xx ]] || ! valid "$p"; then
            log "WARN prune_skipped id=$old"
            continue
        fi
        rm -- "$p/data.tar.gz" "$p/SHA256SUMS"
        rmdir -- "$p"
        log "OK prune id=$old"
    done
}
verify() {
    [[ "$1" =~ $id_re && -d "$repo/$1" && ! -L "$repo/$1" ]] || fail 64 invalid_id
    valid "$repo/$1" || fail 3 "checksum id=$1"
    log "OK verify id=$1"
}
restore() {
    local name=$2
    [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || fail 64 invalid_name
    [[ ! -e "$recover/$name" && ! -L "$recover/$name" ]] || fail 1 destination_exists
    verify "$1"
    stage=$(mktemp -d "$recover/.new.XXXXXXXX")
    python3 "$here/extract.py" "$repo/$1/data.tar.gz" "$stage" || fail 1 extract_rejected
    mv -Tn -- "$stage" "$recover/$name"
    [[ ! -d "$stage" ]] || fail 1 destination_exists
    stage=
    log "OK restore id=$1 name=$name"
}
ticks() {
    awk '$1=="cpu" {for(i=2;i<=9;i++) s+=$i; printf "%.0f %.0f\n",s,$5+$6; exit}' /proc/stat
}
monitor() {
    local ct=${CPU_LIMIT:-85} rt=${RAM_LIMIT:-85} dt=${DISK_LIMIT:-90}
    local max_h=${MAX_AGE_H:-26} t1 i1 t2 i2 cpu ram disk age=NA last=none file
    local -a warnings=()
    limit CPU_LIMIT "$ct" 0 100
    limit RAM_LIMIT "$rt" 0 100
    limit DISK_LIMIT "$dt" 0 100
    limit MAX_AGE_H "$max_h" 1 8760
    read -r t1 i1 < <(ticks)
    sleep 1
    read -r t2 i2 < <(ticks)
    (( t2 > t1 && i2 >= i1 && i2 - i1 <= t2 - t1 )) || fail 1 cpu_sample
    cpu=$(( 100 * (t2 - t1 - i2 + i1) / (t2 - t1) ))
    ram=$(awk '/^MemTotal:/ {t=$2} /^MemAvailable:/ {a=$2; ok=1}
               END {if (!ok || t<=0) exit 1; print int(100*(t-a)/t)}' /proc/meminfo)
    disk=$(df --output=pcent -- "$repo" | awk 'NR==2 {sub(/%/,"",$1); print $1}')
    [[ "$disk" =~ ^[0-9]+$ ]] || fail 1 disk_sample
    if (( cpu >= ct )); then warnings+=(CPU); fi
    if (( ram >= rt )); then warnings+=(RAM); fi
    if (( disk >= dt )); then warnings+=(DISK); fi
    scan
    if (( ${#points[@]} == 0 )); then
        warnings+=(NO_BACKUP)
    else
        last=${points[-1]}
        file="$repo/$last/SHA256SUMS"
        if ! valid "$repo/$last"; then
            warnings+=(CHECKSUM)
        else
            age=$(( $(date +%s) - $(stat -c %Y -- "$file") ))
            if (( age >= max_h * 3600 )); then warnings+=(STALE); fi
            if (( age < 0 )); then warnings+=(CLOCK); fi
        fi
    fi
    local stats="cpu=$cpu% ram=$ram% disk=$disk% age_s=$age id=$last"
    if (( ${#warnings[@]} )); then
        log "WARN monitor $stats alerts=${warnings[*]}"
        exit 2
    fi
    log "OK monitor $stats"
}
case "$action" in
    backup) backup ;;
    list) scan; for v in "${points[@]}"; do echo "$v"; done ;;
    verify) verify "$2" ;;
    restore) restore "$2" "$3" ;;
    monitor) monitor ;;
esac
