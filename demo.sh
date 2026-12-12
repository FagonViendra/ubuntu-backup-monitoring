#!/usr/bin/env bash
# Kịch bản độc lập, không sửa kho lâu dài của người dùng.
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
unset KEEP CPU_LIMIT RAM_LIMIT DISK_LIMIT MAX_AGE_H RESERVE_MIB
tmp=$(mktemp -d /tmp/ulab-demo.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
export LAB_HOME="$tmp/lab"
run() { bash lab.sh "$@"; }
expected() {
    local want=$1 rc=0; shift
    run "$@" || rc=$?
    echo "exit=$rc (expected=$want)"
    [[ "$rc" == "$want" ]]
}
printf '\n1. Tạo mốc A với cấu hình đúng và giữ bản đối chiếu độc lập.\n'
run init
cp -a "$LAB_HOME/source" "$tmp/reference"
cat "$LAB_HOME/source/etc/site.conf"
run backup
a=$(run list)
run verify "$a"
printf '\n2. Sửa nhầm cổng, sao lưu mốc B rồi mô phỏng hỏng gói B.\n'
printf 'port=9090\nmode=lab\n' > "$LAB_HOME/source/etc/site.conf"
run backup
b=$(run list | tail -1)
[[ "$a" != "$b" ]]
printf 'damaged' >> "$LAB_HOME/repo/$b/data.tar.gz"
printf '\n3. Giám sát phát hiện lỗi. Hệ thống chặn khôi phục từ B.\n'
expected 2 monitor
expected 3 restore "$b" rejected
[[ ! -e "$LAB_HOME/recovered/rejected" ]]
printf '\n4. Khôi phục từ A vào thư mục riêng. Đối chiếu toàn bộ cây tệp.\n'
run restore "$a" good
diff -qr -- "$tmp/reference" "$LAB_HOME/recovered/good"
printf 'diff -qr exit=0\n'
printf 'Tệp tham chiếu và tệp khôi phục (SHA-256)\n'
(cd "$tmp"; sha256sum reference/etc/site.conf lab/recovered/good/etc/site.conf)
printf 'Nguồn hiện tại    '; head -1 "$LAB_HOME/source/etc/site.conf"
printf 'Bản khôi phục     '; head -1 "$LAB_HOME/recovered/good/etc/site.conf"
grep -qx port=9090 "$LAB_HOME/source/etc/site.conf"
grep -qx port=8080 "$LAB_HOME/recovered/good/etc/site.conf"
printf 'PASS 5/5 tệp trùng khớp. Không ghi đè dữ liệu nguồn.\n'
