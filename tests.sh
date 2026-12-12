#!/usr/bin/env bash
# Mỗi ca kiểm tra cả mã thoát và tác động có thể quan sát.
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
unset KEEP RESERVE_MIB CPU_LIMIT RAM_LIMIT DISK_LIMIT MAX_AGE_H
tmp=$(mktemp -d /tmp/ulab-tests.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
export LAB_HOME="$tmp/thu muc"
src="$LAB_HOME/source"
repo="$LAB_HOME/repo"
dst="$LAB_HOME/recovered"
n=0
ok() { ((++n)); printf 'PASS T%02d  %s\n' "$n" "$1"; }
run() { bash lab.sh "$@"; }
expect() {
    local want=$1 pattern=$2 rc=0; shift 2
    "$@" > "$tmp/log" 2>&1 || rc=$?
    if [[ "$rc" != "$want" ]] || ! grep -Fq -- "$pattern" "$tmp/log"; then
        cat "$tmp/log"; echo "Wanted $want and $pattern, got $rc"; exit 1
    fi
}
expect 0 'OK init' run init
[[ $(find "$src" -type f | wc -l) == 5 && $(stat -c %a "$LAB_HOME") == 700 ]]
expect 64 'mkdir' run init
ok 'Khởi tạo 5 tệp, quyền 700 và từ chối khởi tạo đè'
expect 2 'NO_BACKUP' run monitor
ok 'Kho chưa có bản sao phát cảnh báo NO_BACKUP'
expect 0 'OK backup' run backup
a=$(run list)
expect 0 'OK verify' run verify "$a"
(cd "$repo/$a"; sha256sum -c --status SHA256SUMS)
ok 'Gói hợp lệ và GNU sha256sum xác minh độc lập'
expect 0 'OK restore' run restore "$a" v1
diff -qr "$src" "$dst/v1"
[[ -f "$dst/v1/.version" && -f "$dst/v1/srv/site/ghi chú.txt" ]]
ok 'Khôi phục cả tệp ẩn và tên tiếng Việt có dấu cách'
echo 'port=9090' > "$src/etc/site.conf"
expect 1 destination_exists run restore "$a" v1
grep -qx port=8080 "$dst/v1/etc/site.conf"
grep -qx port=9090 "$src/etc/site.conf"
ok 'Từ chối ghi đè đích có sẵn và giữ nguyên nguồn'
expect 64 invalid_id run verify ../source
expect 64 invalid_name run restore "$a" '../x'
[[ ! -e "$LAB_HOME/x" ]]
ok 'Từ chối ID và tên đích nằm ngoài phạm vi cho phép'
mv "$src" "$tmp/hold"
expect 1 missing_source run backup
[[ $(run list) == "$a" ]]
mkdir "$src"; expect 1 empty_source run backup; rmdir "$src"
mv "$tmp/hold" "$src"
ok 'Nguồn thiếu hoặc rỗng không tạo phiên bản mới'
ln -s site.conf "$src/etc/link"
expect 1 unsupported_entry run backup
unlink "$src/etc/link"
ok 'Liên kết tượng trưng trong nguồn bị từ chối'
# Một df thử nghiệm chỉ báo 1 MiB trống, không phụ thuộc kích thước ổ thật.
mkdir "$tmp/space"
printf '#!/bin/bash\necho Avail\necho 1048576\n' > "$tmp/space/df"
chmod 700 "$tmp/space/df"
expect 1 low_space env PATH="$tmp/space:$PATH" bash lab.sh backup
[[ $(run list) == "$a" ]]
ok 'Dung lượng dự phòng vượt chỗ trống, kho không đổi'
(
    flock -x 8
    expect 75 busy run backup
) 8>>"$LAB_HOME/.lock"
[[ $(run list) == "$a" ]]
ok 'Khóa đang bận, lần sao lưu thứ hai thoát 75'
expect 64 invalid_KEEP env KEEP=0 bash lab.sh backup
expect 64 invalid_RAM_LIMIT env RAM_LIMIT=110 bash lab.sh monitor
ok 'Từ chối cấu hình ngoài miền giá trị'
expect 0 'OK monitor' env CPU_LIMIT=100 RAM_LIMIT=100 DISK_LIMIT=100 bash lab.sh monitor
ok 'Đọc /proc và df trên kho hợp lệ với ngưỡng thử 100%'
expect 2 'alerts=CPU RAM DISK' env CPU_LIMIT=0 RAM_LIMIT=0 DISK_LIMIT=0 bash lab.sh monitor
ok 'Hạ ba ngưỡng xuống 0% để kiểm tra nhánh cảnh báo'
touch -d '27 hours ago' "$repo/$a/SHA256SUMS"
expect 2 STALE run monitor
touch "$repo/$a/SHA256SUMS"
ok 'Tuổi bản sao 27 giờ vượt ngưỡng 26 giờ'
expect 0 'OK backup' run backup
b=$(run list | tail -1)
echo 'damaged' >> "$repo/$b/data.tar.gz"
expect 3 checksum run verify "$b"
expect 2 CHECKSUM run monitor
expect 3 checksum run restore "$b" bad
[[ ! -e "$dst/bad" ]]
ok 'Sửa gói mới nhất, giám sát cảnh báo và chặn khôi phục'
expect 0 'OK restore' run restore "$a" fallback
diff -qr "$dst/v1" "$dst/fallback"
grep -qx port=9090 "$src/etc/site.conf"
ok 'Chọn bản trước còn tốt và bảo toàn cấu hình hiện tại'
# Dùng một kho mới để tách các ca quay vòng khỏi gói hỏng B.
export LAB_HOME="$tmp/rotation"
run init > /dev/null
for x in {1..8}; do
    echo "$x" > "$LAB_HOME/source/counter"
    run backup > /dev/null
    if ((x==1)); then oldest=$(run list); fi
done
[[ $(run list | wc -l) == 7 && ! -e "$LAB_HOME/repo/$oldest" ]]
# Đọc hết đầu ra để tránh SIGPIPE trong chế độ pipefail.
run restore "$(run list | sed -n '1p')" first > /dev/null
[[ $(cat "$LAB_HOME/recovered/first/counter") == 2 ]]
ok 'Sau 8 lần sao lưu hợp lệ, giữ đúng các phiên bản 2 đến 8'
before=$(run list)
mkdir "$tmp/bin"
printf '#!/bin/bash\nexit 42\n' > "$tmp/bin/tar"
chmod 700 "$tmp/bin/tar"
expect 42 'rc=42' env PATH="$tmp/bin:$PATH" bash lab.sh backup
[[ $(run list) == "$before" && -z $(find "$LAB_HOME/repo" -name '.new.*' -print -quit) ]]
ok 'Giả lập tar lỗi 42, dọn thư mục tạm và giữ nguyên 7 bản cũ'
p="$LAB_HOME/repo/$(run list | sed -n '1p')"
printf 'extra' >> "$p/data.tar.gz"
expect 0 'prune_skipped' run backup
[[ -d "$p" && $(run list | wc -l) == 8 ]]
ok 'Không tự xóa bản cũ sai checksum khi quay vòng'
p="$LAB_HOME/repo/$(run list | tail -1)"
mv "$p/SHA256SUMS" "$p/saved"
expect 3 checksum run verify "$(run list | tail -1)"
mv "$p/saved" "$p/SHA256SUMS"
ok 'Thiếu tệp kiểm tra, verify dừng với mã 3'
mkdir "$tmp/odd"
ln -s target "$tmp/odd/link"
tar -czf "$p/data.tar.gz" -C "$tmp/odd" .
(cd "$p" && sha256sum data.tar.gz > SHA256SUMS)
expect 1 extract_rejected run restore "$(run list | tail -1)" invalid
[[ ! -e "$LAB_HOME/recovered/invalid" ]]
ok 'Bộ lọc từ chối liên kết trong gói dù mã băm trùng'
grep -q 'WARN monitor' "$tmp/thu muc/events.log"
grep -q 'ERROR backup' "$LAB_HOME/events.log"
grep -q 'OK prune' "$LAB_HOME/events.log"
ok 'Nhật ký phân biệt thành công, cảnh báo và lỗi'
printf 'RESULT %d/%d PASS\n' "$n" "$n"
