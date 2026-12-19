#!/usr/bin/env bash
# Phục hồi trang chủ qua Nginx riêng, chỉ lắng nghe trên 127.0.0.1.
set -Eeuo pipefail
umask 077
export LC_ALL=C
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
step=0
if [[ ${1:-} == --step ]]; then step=1; shift; fi
total=7
if ((step)) && [[ ${1:-} == --web-only ]]; then total=4; shift; fi
record=''
if [[ ${1:-} == --record && $# == 2 ]]; then record=$2; shift 2; fi
(( $# == 0 )) || { echo 'bash web-demo.sh [--step [--web-only]] [--record NEW_FILE]' >&2; exit 64; }
if [[ -n "$record" && ( -e "$record" || -L "$record" ) ]]; then echo 'Tệp ghi đã tồn tại.' >&2; exit 64; fi
(( EUID != 0 )) || { echo 'Dùng tài khoản thường, không cần sudo.' >&2; exit 64; }
for tool in python3 curl tar sha256sum flock cmp; do command -v "$tool" >/dev/null; done
nginx=${NGINX_BIN:-$(command -v nginx || true)}
[[ -n "$nginx" ]] || nginx=/usr/sbin/nginx
[[ -x "$nginx" ]] || { echo 'Xem hướng dẫn tải Nginx trong README.md.' >&2; exit 69; }
sandbox=$(mktemp -d /tmp/ulab-web.XXXXXXXX)
pid=
cleanup(){
    if [[ -n "$pid" ]]; then
        if kill -0 "$pid" 2>/dev/null; then kill -QUIT "$pid" 2>/dev/null || true; fi
        wait "$pid" 2>/dev/null || true
    fi
    if [[ "$sandbox" == /tmp/ulab-web.???????? ]]; then rm -rf -- "$sandbox"; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
export LAB_HOME="$sandbox/lab"
unset KEEP RESERVE_MIB MAX_AGE_H
export CPU_LIMIT=100 RAM_LIMIT=100 DISK_LIMIT=100
lab(){ bash "$here/lab.sh" "$@"; }
probe(){
   local hash=NA status=OK
   if [[ $1 == 200 ]]; then hash=$(sha256sum "$sandbox/page" | cut -d' ' -f1); else status=WARN; fi
   printf '%s %s http code=%s stage=%s sha256=%s\n' "$(date -u +%FT%TZ)" "$status" "$1" "$2" "$hash" >> "$LAB_HOME/events.log"
}
titles=(
    ''
    'Trang gốc hoạt động và sao lưu bản A'
    'Làm hỏng bản B và gây lỗi mất trang chủ'
    'Phát hiện sai SHA-256 và chặn khôi phục B'
    'Khôi phục trang từ A và đối chiếu nội dung'
    'Ổ đĩa đầy, chặn sao lưu trước khi nén'
    'RAM cao, cảnh báo khi vượt ngưỡng'
    'Tài nguyên trở lại bình thường'
)
heading(){
    ((step)) || return 0
    local n=$1 kind='NGINX THẬT' color='' reset=''
    if ((n > 4)); then kind='MÔ PHỎNG'; fi
    if [[ -t 1 && -z ${NO_COLOR:-} && ${TERM:-} != dumb ]]; then
        color=$'\033[1;36m'
        if ((n > 4)); then color=$'\033[1;33m'; fi
        reset=$'\033[0m'
    fi
    printf '\n%s===========================================================\n' "$color"
    printf ' BƯỚC %d/%d  |  %s\n %s\n' "$n" "$total" "$kind" "${titles[n]}"
    printf '===========================================================%s\n' "$reset"
    # A tiny, separate marker keeps presentation steps out of the real event log.
    printf '%s/%s %s\n' "$n" "$total" "${titles[n]}" > "$sandbox/step.new"
    mv -f -- "$sandbox/step.new" "$sandbox/demo-step"
}
pause_after(){
    ((step)) || return 0
    local current=$1 hint=$2 next
    next=$((current + 1))
    printf '\n%s\n' "$hint"
    if ((current < total)); then
        printf 'Nhấn Enter → %d/%d · %s ' "$next" "$total" "${titles[next]}"
    else
        printf 'Nhấn Enter để kết thúc và đóng Nginx tạm. '
    fi
    if ! IFS= read -r _; then printf '\nĐã dừng demo.\n'; exit 0; fi
}
now(){ python3 -c 'import time;print(time.monotonic_ns()//1000000)'; }
port=$(python3 -c 'import socket
with socket.socket() as s:
    s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
url="http://127.0.0.1:$port/index.html"
get(){ curl -q --noproxy '*' -sS --max-time 3 -o "$sandbox/page" -w '%{http_code}' "$url"; }
heading 1
lab init
src="$LAB_HOME/source/srv/site"
cp -- "$here/index.html" "$src/index.html"
cp -- "$src/index.html" "$sandbox/expected"
ln -s -- "$src" "$sandbox/live"
mkdir -p "$sandbox/logs"
cat > "$sandbox/nginx.conf" <<CONF
daemon off;
worker_processes 1;
pid $sandbox/nginx.pid;
error_log $sandbox/nginx.log;
events { worker_connections 32; }
http {
  access_log off;
  client_body_temp_path $sandbox/body;
  proxy_temp_path $sandbox/proxy;
  fastcgi_temp_path $sandbox/fastcgi;
  uwsgi_temp_path $sandbox/uwsgi;
  scgi_temp_path $sandbox/scgi;
  server {
    listen 127.0.0.1:$port;
    server_name localhost;
    root $sandbox/live;
    default_type text/html;
    add_header Cache-Control no-store always;
    location / { try_files \$uri =404; }
  }
}
CONF
"$nginx" -v 2>&1
opts=(-e stderr -p "$sandbox/" -c "$sandbox/nginx.conf")
"$nginx" "${opts[@]}" -t -q
"$nginx" "${opts[@]}" &
pid=$!
for ((i=0;i<100;i++)); do
    kill -0 "$pid" || { cat "$sandbox/nginx.log" >&2; exit 1; }
    if [[ -f "$sandbox/nginx.pid" && $(<"$sandbox/nginx.pid") == "$pid" ]] &&
        [[ $(get 2>/dev/null || true) == 200 ]]; then break; fi
    sleep .05
done
[[ $(<"$sandbox/nginx.pid") == "$pid" && $(get) == 200 ]]
cmp "$sandbox/expected" "$sandbox/page"
echo "1. Trang gốc  $url"
echo "HTTP 200  SHA-256 $(sha256sum "$sandbox/page" | cut -d' ' -f1)"
lab backup
a=$(lab list | tail -n1)
python3 "$here/job.py" monitor || [[ $? == 2 ]]
probe 200 initial
pause_after 1 'Mở URL phía trên để xem trang A đang trả HTTP 200.'
heading 2
# B là một phiên bản khác. Sau khi tạo xong, làm hỏng gói B để thử phát hiện lỗi.
printf '<h1>Trang dang bao tri</h1>\n' >"$src/index.html"
lab backup
b=$(lab list | tail -n1)
[[ "$a" != "$b" ]]
printf damaged >> "$LAB_HOME/repo/$b/data.tar.gz"
mv -- "$src/index.html" "$sandbox/held"
[[ $(get) == 404 ]]
start=$(now)
probe 404 missing
echo '2. Trang chủ đã bị di chuyển trong thư mục thử nghiệm. HTTP 404'
pause_after 2 'Nhấn F5 trên cùng URL để thấy lỗi 404.'
heading 3
rc=0
python3 "$here/job.py" monitor || rc=$?
[[ "$rc" == 2 ]] && grep -q 'WARN monitor .*CHECKSUM' "$LAB_HOME/events.log" || exit 1
rc=0
lab restore "$b" bad 2>&1 || rc=$?
[[ "$rc" == 3 && ! -e "$LAB_HOME/recovered/bad" ]]
echo '3. CHECKSUM  monitor=2  restore_B=3  rejected_before_extract=yes'
pause_after 3 'Gói B bị từ chối trước khi giải nén. Trang vẫn trả 404.'
heading 4
lab restore "$a" good
ok="$LAB_HOME/recovered/good/srv/site"
cmp -- "$sandbox/expected" "$ok/index.html"
ln -s -- "$ok" "$sandbox/next"
mv -Tf -- "$sandbox/next" "$sandbox/live"
[[ $(get) == 200 && ! -f "$src/index.html" ]]
cmp "$sandbox/expected" "$sandbox/page"
end=$(now)
probe 200 restored
if [[ -n "$record" ]]; then (set -C; cat "$LAB_HOME/events.log" > "$record"); fi
echo "4. Trang khôi phục trên cùng URL. HTTP 200  SHA-256 $(sha256sum "$sandbox/page" | cut -d' ' -f1)"
echo 'PASS Nginx 200/404/200  cmp=0  source_untouched=yes  latest_archive=damaged'
if ((step)); then
    pause_after 4 'Nhấn F5 để thấy trang A đã trở lại. Nội dung khớp từng byte.'
    if ((total == 7)); then
        for stage in 5 6 7; do
            heading "$stage"
            python3 -B -X utf8 "$here/simulate.py" --web-step "$stage"
            if ((stage == 7)); then
                [[ $(get) == 200 && ! -f "$src/index.html" ]]
                cmp "$sandbox/expected" "$sandbox/page"
                pause_after 7 'Kiểm tra Nginx thật lần cuối đạt HTTP 200 và cmp=0.'
            else
                pause_after "$stage" 'Các số liệu trên là giả lập. Trang A vẫn được phục vụ.'
            fi
        done
    fi
else
    echo "elapsed_ms=$((end-start))"
fi
