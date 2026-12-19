# System Backup and Monitoring

**Automated System Backup and Monitoring on Ubuntu Linux**  
Linux and Open Source Software, 26K1-INS316901

Điều gì xảy ra nếu website mất trang chủ đúng lúc bản sao lưu mới nhất bị hỏng? Bài thực hành này thử khôi phục một phiên bản cũ, kiểm tra từng byte của phản hồi Nginx và cho thấy vì sao website có thể trở lại bình thường trong khi kho vẫn báo lỗi.

<p align="center">
  <img src="mo-phong/05-restore.gif" width="540" alt="Mô phỏng 3D quá trình đưa nội dung từ bản sao lưu về máy chủ web">
</p>

Bash điều phối GNU tar, gzip, SHA-256 và flock. Hai bộ hẹn giờ systemd chạy sao lưu và giám sát theo lịch riêng. Python kiểm tra tệp khi giải nén, hỗ trợ kho phụ và hiển thị nhật ký. Phạm vi là cây tệp mẫu trên Ubuntu 24.04 LTS. Bài thực hành không tạo ảnh toàn bộ ổ đĩa.

## Chạy nhanh

Trên Ubuntu, chọn một thư mục đích mới. Nếu cần dùng cấu hình systemd đi kèm, giữ đường dẫn `~/ubuntu-lab` bên dưới. Có thể tải [gói ZIP trong mục Releases](https://github.com/FagonViendra/ubuntu-backup-monitoring/releases/latest), giải nén rồi chạy hai lệnh cuối trong thư mục vừa giải nén.

```bash
git clone https://github.com/FagonViendra/ubuntu-backup-monitoring.git ~/ubuntu-lab
cd ~/ubuntu-lab
sha256sum --quiet -c SHA256SUMS
bash demo.sh
```

Trong Terminal, nhấn **Enter** trước mỗi bước trong bốn bước. Dòng cuối báo `PASS 5/5` khi cả năm tệp khôi phục khớp bản tham chiếu. Chạy `bash demo.sh --auto` để bỏ qua các lần chờ. Tập lệnh chạy bằng tài khoản thường và tự dọn dữ liệu thử. Lịch systemd và kết nối Telegram đều tắt mặc định.

Để trình diễn cả **khôi phục Nginx, đầy ổ đĩa và RAM cao**, [chuẩn bị Nginx](#trình-diễn-nginx-và-sự-cố-tài-nguyên) rồi chạy `bash web-demo.sh --step`. Có thể [mở bảng giám sát trực tiếp](#bảng-giám-sát-và-bản-phát-lại) để chiếu lên màn hình. [Thư mục ui](ui/) chứa mã HTML, CSS, JavaScript, ảnh, phông chữ và cách dựng lại hai trang.

## Xem lại sự cố trên trình duyệt

Sau khi tải dự án, mở `mo-phong/Ubuntu-Lab-3D.html` trực tiếp trong trình duyệt để xoay mô hình, chọn từng thành phần và xem các mốc khôi phục. Tab **Mã nguồn** và **Nhật ký** trong mô hình sử dụng [phiên bản ngày 12/12/2026](https://github.com/FagonViendra/ubuntu-backup-monitoring/tree/2766636ae837849da80996f5ced69f40550f89e4) để giữ đúng số dòng và thời điểm của lần chạy đó. Mã chạy hiện tại nằm ở thư mục gốc.

Để tạo bộ bảy hoạt cảnh riêng, chạy lệnh sau tại thư mục gốc với Python 3.12, sau đó mở `Demo-Ubuntu-3D.html`. Trên Windows có thể thay `python3` bằng `py`. Tệp đích phải chưa tồn tại.

```bash
python3 build-gallery.py
```

Tệp HTML chạy ngoại tuyến, có bảy hoạt cảnh 3D và nhật ký Nginx của một lần thử đã ghi. Chọn **Mã băm** rồi **Thử bản B** để xem lý do từ chối khôi phục. Chọn **Nhật ký Nginx** rồi **Phát lại** để đi qua bốn mốc. [Mã dựng hoạt cảnh](mo-phong/nguon/) được cung cấp riêng cho người muốn chỉnh mô hình.

## Kết quả tham chiếu

| Thử nghiệm trên Ubuntu 24.04.4 LTS và WSL 2 | Kết quả | Dữ liệu |
| --- | --- | --- |
| Kiểm thử chức năng | 22/22 ca đạt | [T01–T22](evidence/tests.txt) |
| Kiểm thử tích hợp | 12/12 ca đạt | [T23–T34](evidence/integration.txt) |
| Phục hồi trang Nginx | 5/5 lượt đúng nội dung, trung vị 1,822 giây | [Nhật ký 5 lượt](evidence/web.txt) |
| Đối chiếu tệp sau giải nén | 15/15 lượt có `diff_rc=0` | [Số liệu CSV](evidence/benchmark.csv) |

Chạy `python3 results.py` để tính lại số liệu. Kịch bản Nginx biết trước bản A và gọi giám sát ngay khi gặp lỗi. Kho phụ thử nghiệm dùng tmpfs trên cùng máy. Các ca kiểm thử Telegram sử dụng API mô phỏng.

## Chọn phần cần dùng

| Mục đích | Thao tác |
| --- | --- |
| Thử khôi phục tệp trong một phút | Chạy `bash demo.sh` rồi nhấn Enter cho từng bước. Dùng `bash demo.sh --auto` để chạy liền. |
| Trình diễn đầy ổ đĩa, CPU hoặc RAM cao | Mở [mô phỏng tài nguyên](#mô-phỏng-tài-nguyên) hoặc chạy `python3 -B simulate.py all`. |
| Trình diễn một sự cố web | Chuẩn bị Nginx rồi chạy `bash web-demo.sh --step`. |
| Xem lại sự cố không cần Ubuntu | Tạo rồi mở `Demo-Ubuntu-3D.html` bằng trình duyệt, chọn **Nhật ký Nginx** rồi **Phát lại**. |
| Kiểm chứng 34 ca | Chạy `bash tests.sh` và `python3 -B integration.py`. |
| Tính lại số liệu của báo cáo | Chạy `python3 results.py`. Chương trình đọc hai tệp gốc trong `evidence/`. |
| Chuẩn bị thuyết trình | Xem [bảy GIF](mo-phong/) và [mã dựng cảnh](mo-phong/nguon/). |

Chạy lệnh từ thư mục `ubuntu-lab` trên hệ thống tệp Linux bằng tài khoản thường. Dùng `sha256sum -c SHA256SUMS` sau khi tải mã nguồn để đối chiếu từng tệp. Danh sách mã băm giúp phát hiện tệp bị thay đổi trong quá trình sao chép. Giữ thư mục `evidence/` để đối chiếu với các lần chạy sau.

## Chạy demo trong một lệnh

Mở Terminal tại thư mục `ubuntu-lab` trên Ubuntu 24.04 LTS rồi chạy

```bash
bash demo.sh
```

Không cần sudo, không cài dịch vụ và không sửa cấu hình mạng. Kịch bản tạo kho mới trong `/tmp`, sửa tệp mẫu và làm hỏng một gói thử nghiệm. Kho tạm được dọn khi kịch bản kết thúc. Dòng cuối phải báo `PASS 5/5`.

| Dấu hiệu | Ý nghĩa |
| --- | --- |
| `alerts=CHECKSUM` và `exit=2` | Giám sát phát hiện bản B đã đổi sau khi lưu mã băm. |
| `ERROR restore checksum` và `exit=3` | Chương trình chặn B trước khi giải nén. Đây là lỗi được tạo có chủ đích. |
| `diff -qr exit=0` | Bản A đã giải nén trùng cây tham chiếu về tên và nội dung tệp. |
| Nguồn 9090, bản khôi phục 8080 | Thao tác khôi phục giữ nguyên tệp đang dùng. |

Có thể xem [nhật ký của demo](evidence/demo.txt) để đối chiếu từng bước.

## Mô phỏng tài nguyên

Mở `mo-phong/Tai-nguyen.html` trực tiếp trong trình duyệt sau khi tải dự án. Cũng có thể bấm **Mô phỏng tài nguyên** trên bảng giám sát để mở một tab riêng. Chọn **Tổng hợp**, **Đầy ổ đĩa**, **CPU cao** hoặc **RAM cao**. Nhấn **Enter** để chuyển bước. Phím **←** và **→** cho phép xem lại từng mốc.

Trong Terminal, dùng một trong các lệnh sau. Mỗi lần nhấn Enter sẽ hiện thêm một bước. Thêm `--auto` để in cả bốn bước.

```bash
python3 -B simulate.py all
python3 -B simulate.py disk
python3 -B simulate.py cpu
python3 -B simulate.py ram
```

Kịch bản tổng hợp có bốn mốc. Các giá trị, thời gian và mã trả về trong bảng đều là mô phỏng.

| Mốc | CPU | RAM | Ổ đĩa | Kết quả dự kiến |
| --- | --- | --- | --- | --- |
| Bình thường | 22% | 48% | 70% | Giám sát trả 0. |
| Cảnh báo | 88% | 89% | 92% | Giám sát báo `CPU RAM DISK`, mã 2. Vẫn đủ chỗ để tạo gói. |
| Nguy cấp | 99% | 98% | 100% | Giám sát vẫn trả 2. Kiểm tra dung lượng báo `low_space`, mã 1 trước khi nén. |
| Phục hồi | 21% | 48% | 72% | Giám sát trở về 0 và dung lượng lại đủ. |

Mỗi mốc thêm 15 mẫu giả lập. Ngưỡng mặc định trong `lab.sh` là CPU và RAM từ 85%, ổ đĩa từ 90%. Kiểm tra dung lượng dùng ổ giả định 1.024 MiB, dữ liệu nguồn 8 MiB và dự phòng 16 MiB. Vì vậy cần tối thiểu 24 MiB trống. Riêng cảnh báo CPU hay RAM cao không chặn sao lưu.

Chương trình dùng số liệu dựng sẵn trong bộ nhớ, tách biệt với dữ liệu thật. Nó không tạo tệp để lấp ổ, tạo tải thử, gọi sao lưu, gửi cảnh báo, ghi nhật ký hệ thống hay thay đổi phiên Nginx. Trang HTML hoạt động ngoại tuyến. Chạy `python3 -B -m unittest -v test_simulation` để kiểm tra mô phỏng.

## Điều kiện chạy

Môi trường đã thử là Ubuntu 24.04.4 LTS trên WSL 2, Bash 5.2, Python 3.12, GNU tar, gzip, GNU Coreutils, findutils, diffutils, util-linux (flock), awk, grep và sed. Phần thực hành sử dụng thư viện chuẩn của Python. Mã dựng 3D là phần tùy chọn riêng. Tệp shell dùng dấu xuống dòng LF. Với WSL, nên dùng Git trong Terminal Ubuntu và lưu dự án trên hệ thống tệp Linux để giữ quyền Unix.

Một số lệnh chạy được khi chưa bật systemd

```bash
bash demo.sh
bash tests.sh
python3 benchmark.py
```

`tests.sh` phải in `RESULT 22/22 PASS` trên máy có đủ chỗ và đang hoạt động bình thường. T09 thay lệnh df trong đúng một tiến trình để giả lập ổ chỉ còn 1 MiB. T13 hạ ngưỡng về 0% và T18 giả lập tar trả 42. Dữ liệu trong `evidence/` là kết quả đã lưu của lần đo đưa vào báo cáo. Nếu muốn ghi kết quả của máy khác, hãy dùng tệp mới.

```bash
python3 benchmark.py > ket-qua-moi.csv
```

Mỗi lượt xử lý 8 MiB dữ liệu tổng hợp. Chương trình chạy 5 lượt cho mỗi bộ, thay đổi thứ tự ba bộ sau từng vòng. `backup_ms` và `restore_ms` đo thời gian của lệnh tương ứng, không gồm tạo dữ liệu và chạy `diff`. Hãy so sánh cột `diff_rc` trước. Mã 0 cho biết hai cây không có khác biệt về tên và nội dung. Số byte và thời gian có thể thay đổi giữa các máy.

## Trình diễn Nginx và sự cố tài nguyên

Bài này cần `curl`, `cmp`, Python 3.12 và Nginx. Kịch bản khởi chạy một tiến trình Nginx riêng trên cổng trống của `127.0.0.1`. Cấu hình, PID và nhật ký nằm trong thư mục tạm. Không cần sửa dịch vụ web có sẵn. Nếu máy có `/usr/sbin/nginx` hoặc lệnh `nginx` trong PATH, chạy ngay phần trình diễn. Nếu chưa có, có thể tải gói của Ubuntu 24.04 từ kho APT đã cấu hình và giải nén riêng trước buổi học.

```bash
tools=$(mktemp -d)
(cd "$tools" && apt-get download nginx && dpkg-deb -x nginx_*.deb pkg)
export NGINX_BIN="$tools/pkg/usr/sbin/nginx"
"$NGINX_BIN" -v
```

Cách này cần mạng lúc tải và các thư viện phụ thuộc đã có trên máy. Chạy các lệnh tiếp theo trong cùng cửa sổ để giữ biến `NGINX_BIN`. Nếu thiếu thư viện, dùng máy Ubuntu có Nginx hoạt động hoặc bản ghi ngoại tuyến.

```bash
bash web-demo.sh --step
```

1. Mở đúng URL mà Terminal in ra. Trang gốc trả HTTP 200. Địa chỉ này chỉ tồn tại khi kịch bản đang chạy.
2. Nhấn Enter. Chương trình di chuyển trang trong thư mục mẫu. Tải lại cùng URL để nhìn thấy HTTP 404.
3. Nhấn Enter. Giám sát phát hiện `CHECKSUM`. Lệnh khôi phục B bị từ chối với mã 3 trước khi giải nén.
4. Nhấn Enter. Chương trình chọn A, đối chiếu nội dung, đổi đích phục vụ của Nginx rồi kiểm tra lại. Làm mới URL để xem trang gốc.
5. Nhấn Enter để **mô phỏng đầy ổ**. Ổ giả lập đạt 100%, còn 0 MiB. Với yêu cầu 24 MiB, phép kiểm tra dung lượng báo `low_space` và minh họa việc chặn sao lưu trước khi nén.
6. Nhấn Enter để **mô phỏng RAM cao**. Dung lượng ổ đĩa đã đủ, RAM giả lập đạt 98%, vượt ngưỡng 85%. Giám sát cảnh báo `RAM` với mã 2.
7. Nhấn Enter để **mô phỏng phục hồi tài nguyên**. Các chỉ số giả lập trở về dưới ngưỡng. Kịch bản kiểm tra lại trang Nginx thật vẫn trả HTTP 200 và trùng từng byte với bản gốc.

Bước 1 tự chạy. Mỗi lần dừng có tiêu đề và lời nhắc bước kế tiếp. Nhấn Enter sau bước 7 để đóng Nginx tạm và dọn dữ liệu mẫu. Nếu chỉ cần bốn bước Nginx ban đầu, chạy `bash web-demo.sh --step --web-only`. Chế độ tự động `bash web-demo.sh` vẫn chỉ đo bốn mốc Nginx.

Các bước 5–7 chỉ dùng số liệu dựng sẵn. Bảng giám sát mới hiển thị chúng trong khung **MÔ PHỎNG** riêng, còn biểu đồ Ubuntu tiếp tục dùng số đo thật. Tệp `--record` và nút **Phát lại** giữ bốn mốc web. Các cảnh báo giả lập không đi vào nhật ký thật.

Để kiểm thử cả hai luồng khi đã có Nginx, chạy `python3 -B -m unittest -v test_web_steps`. Hai ca này tạo bản sao tạm của mã nguồn, nhấn Enter qua từng bước bằng một tiến trình riêng và đối chiếu nội dung HTTP, trạng thái mô phỏng cùng nhật ký.

Hai bài thực hành độc lập. `demo.sh` minh họa cấu hình 8080 và 9090 bằng một tệp văn bản. `web-demo.sh` dùng cổng do hệ điều hành cấp và tạo sự cố bằng cách di chuyển `index.html`. Cả hai cùng thêm 7 byte vào bản B để thử cơ chế từ chối gói hỏng.

### Lưu nhật ký và đo lại

```bash
out=$(mktemp -d)
for i in 1 2 3 4 5; do
    echo "Trial $i"
    bash web-demo.sh --record "$out/run$i.log" || break
done > "$out/web.txt"
python3 results.py --web "$out/web.txt"
python3 dashboard.py --log "$out/run1.log" --export "$out/xem-lai.html"
printf 'Thư mục kết quả %s\n' "$out"
```

Chế độ tự động đo sau khi xác nhận HTTP 404 đến khi nhận lại 200 và lệnh `cmp` xác nhận đúng nội dung. Kịch bản biết trước phiên bản A và chủ động gọi giám sát, gồm khoảng một giây lấy mẫu CPU. Khoảng đo không gồm thời gian chờ lịch, phát hiện của con người hay xử lý sự cố hạ tầng. Chế độ `--step` có thời gian người nói chờ giữa các bước nên không tính chỉ số này.

## Bảng giám sát và bản phát lại

Trong Terminal thứ nhất, từ thư mục dự án, chạy

```bash
python3 -B dashboard.py --follow --port 48765
```

Mở `http://127.0.0.1:48765/` và giữ Terminal này hoạt động. Trong Terminal thứ hai ở cùng thư mục, sau khi chuẩn bị Nginx theo phần trên, chạy `bash web-demo.sh --step`. Dashboard nhận cổng từ phiên Nginx mới nhất của cùng dự án, theo dõi cả lúc chuyển sang một phiên mới. Bấm địa chỉ ở đầu bảng để mở trang đang được đo. Bài `bash demo.sh` chỉ kiểm tra tệp, không tạo máy chủ Nginx. Bài này dừng trước mỗi bước khi chạy ở Terminal, có thể ép chờ bằng `--step` hoặc chạy tự động bằng `--auto`.

Mỗi giây, một tiến trình Python dùng chung cho các tab đọc tài nguyên Linux từ `/proc` và hệ thống tệp, gửi GET đến `/index.html`, đọc nhật ký và đối chiếu hai gói đầu tiên với tệp `SHA256SUMS`. Các phép đo giữ trong RAM tối đa 15 phút. Phần trăm UP là tỷ lệ mẫu HTTP 200 trên các lần đo trong cửa sổ đang xem. Vạch đỏ có ít nhất một lần lỗi, vạch xám chưa có dữ liệu. Gói chưa tạo không tính vào mẫu. Một gói trong demo được đọc tối đa 16 MiB, trang web tối đa 4 MiB để tính mã băm.

Bấm từng thẻ để xem chi tiết. Khoảng gián đoạn từ 404 đến 200 dựa trên hai mốc nhật ký chính xác tới giây, gồm cả thời gian dừng trình bày. Bấm **Phát lại** để xem bốn mốc hoặc tải bản ghi HTML bằng biểu tượng tải xuống. Bản ghi dùng số đo đã lưu. Khi phiên kết thúc, bảng giữ kết quả cuối, chờ phiên kế tiếp. Nhấn Ctrl+C trong Terminal chạy dashboard để dừng bộ đo.

Bản HTML do `build-gallery.py` tạo chứa 7 hoạt cảnh và diễn biến ghi sẵn ở `evidence/incident.log`. Nút phát lại chuyển qua bốn mốc với khoảng dừng phục vụ thuyết trình. Thời gian thật nằm trên từng dòng nhật ký UTC. Mở tệp trực tiếp bằng Chrome hoặc Edge sau khi tạo xong. Có thể dùng phím trái và phải để đổi mô phỏng, nút **Ảnh tĩnh** để dừng chuyển động, hoặc **Tải GIF** để lấy tệp của cảnh đang mở.

Có thể xuất một bản chỉ có bảng giám sát hoặc theo dõi đường dẫn nhật ký đang cập nhật.

```bash
python3 dashboard.py --log evidence/incident.log --export xem-lai.html
python3 dashboard.py --log evidence/incident.log --port 48765
```

Mở `http://127.0.0.1:48765/`, nhấn Ctrl+C để dừng. Tệp ví dụ có nội dung cố định. Để theo dõi một kho đang dùng, khởi tạo kho như hướng dẫn bên dưới và chạy `python3 dashboard.py` với cùng `LAB_HOME`. Bảng giám sát chỉ đọc tối đa 300 dòng gần nhất trong phần cuối 256 KiB. Khi xem một nhật ký đã lưu, các mốc HTTP, CPU, RAM và đĩa lấy từ tệp. Không có phép đo mới cho bản ghi ngoại tuyến.

## Kiểm thử tích hợp và kho phụ

```bash
bash tests.sh
python3 -B integration.py
```

Kết quả tham chiếu là `RESULT 22/22 PASS` và `RESULT 12/12 PASS (T23-T34)`. Bài tích hợp dùng `/tmp` và `/dev/shm` trên hai hệ thống tệp có `st_dev` khác nhau. Hai thư mục cần cho phép tài khoản hiện tại ghi tệp. Có thể xem mã thiết bị bằng `stat -c '%d %n' /tmp /dev/shm`. Nhóm T23–T28 kiểm tra sao chép và nhập lại, T29–T32 kiểm tra thông báo, T33–T34 kiểm tra giao diện. Năm lượt Nginx là phép đo riêng.

Ví dụ tạo bản sao thứ hai và lấy lại ở một kho mới trong cùng phiên Terminal.

```bash
export LAB_HOME="$(mktemp -d /tmp/ulab-source.XXXXXXXX)/lab"
bash lab.sh init
vault="$(mktemp -d /dev/shm/ulab-copy.XXXXXXXX)/copies"
python3 mirror.py init "$vault"
python3 job.py backup --vault "$vault"
id=$(bash lab.sh list | tail -n 1)
python3 mirror.py list "$vault"
export LAB_HOME="$(mktemp -d /tmp/ulab-recovery.XXXXXXXX)/lab"
bash lab.sh init
python3 mirror.py pull "$vault" "$id"
bash lab.sh restore "$id" lan1
find "$LAB_HOME/recovered/lan1" -type f | wc -l
python3 job.py monitor
```

Kết quả mong đợi là 5 tệp. `mirror.py push "$vault" "$id"` chép một phiên bản đã có. Thư mục kho phụ phải hoàn toàn mới khi `init`, nằm trên hệ thống tệp khác và thuộc người chạy. Chương trình xác minh mã băm trước và sau khi chép. Gửi lại một phiên bản có nội dung trùng cho kết quả `unchanged`. Kho phụ chưa có chính sách tự dọn riêng.

Trong bài thử, `/dev/shm` dùng tmpfs trên cùng máy, dữ liệu có thể mất khi tắt máy. Để thử ổ thứ hai, chọn một thư mục con chưa tồn tại trên ổ đã gắn, dùng quyền riêng của người chạy và giữ biến `vault` qua các bước. Khác `st_dev` chưa chứng minh độc lập về phần cứng. Không lưu bản sao duy nhất trên tmpfs.

## Cảnh báo khi đổi trạng thái

Mặc định `python3 job.py monitor` ghi `DRY_RUN` khi trạng thái thay đổi. Cùng một lỗi lặp lại cho `NO_CHANGE`. Sau khi điều kiện hết lỗi, chương trình ghi thông báo về `OK`. Hai lệnh `job.py backup` và `job.py monitor` có bộ nhớ trạng thái riêng. Bộ hẹn giờ cung cấp trong `systemd/` gọi trực tiếp `lab.sh`. Chúng không tự sao chép sang kho phụ hay gửi Telegram.

Các ca T31–T32 dùng API giả lập, không cần tài khoản và không gửi tin. Chỉ bật gửi thật khi có sự đồng ý của người nhận. Khi đó dùng tùy chọn `--telegram` với đường dẫn tuyệt đối tới một tệp JSON do tài khoản hiện tại sở hữu, quyền `0600`, nằm ngoài nguồn sao lưu và thư mục nộp bài. Tệp có hai khóa `token` và `chat_id`. Không đưa giá trị thật vào dòng lệnh, ảnh chụp, mã nguồn hay nhật ký. Nếu gửi thất bại, trạng thái cũ được giữ lại để lượt chạy sau có thể thử lại.

## Thử tự động hóa mà không bật lịch thường trực

Cần systemd trong phiên người dùng. Kiểm tra bằng `ps -p 1 -o comm=` và `systemctl --user is-system-running`. Trong WSL, lệnh thứ nhất cần in `systemd`, lệnh thứ hai cần kết nối được trình quản lý dịch vụ của tài khoản.

```bash
bash timer-test.sh
bash retry-test.sh
```

- `timer-test.sh` kiểm tra bốn tệp cấu hình, tính hai thời điểm sao lưu sắp tới, chạy lần lượt hai bộ hẹn giờ tạm với thời gian chờ 2 giây và đối chiếu dữ liệu khôi phục. Kịch bản có thể báo cảnh báo nếu tài nguyên máy thật đã chạm ngưỡng.
- `retry-test.sh` giữ khóa đọc để tái hiện xung đột, sau đó thả khóa. systemd chờ 30 giây rồi thử lại, với giới hạn 3 lần khởi chạy trong 120 giây. Tổng thời gian có thể dài hơn. Dịch vụ tạm đọc trực tiếp các thông số thử lại từ tệp dịch vụ sao lưu.
- Các bài thử tạo đơn vị systemd riêng có tên ngẫu nhiên. Chúng kết thúc sau khi thử, không bật lịch hằng ngày cho người dùng.

## Tự chọn phiên bản và khôi phục

Các lệnh dưới đây dùng kho tạm độc lập. Trong phiên này, `LAB_HOME` xác định kho. Mở Terminal mới hoặc dùng `unset LAB_HOME` để trở lại vị trí mặc định. Không trỏ biến này đến thư mục tài liệu, thư mục nhà hoặc thư mục hệ thống.

```bash
export LAB_HOME="$(mktemp -d)/lab"
bash lab.sh init
bash lab.sh backup
a=$(bash lab.sh list | tail -n 1)
bash lab.sh verify "$a"
sed -i s/8080/9090/ "$LAB_HOME/source/etc/site.conf"
bash lab.sh backup
bash lab.sh list
bash lab.sh restore "$a" lan-thu-1
head -n 1 "$LAB_HOME/source/etc/site.conf"
head -n 1 "$LAB_HOME/recovered/lan-thu-1/etc/site.conf"
bash lab.sh monitor
tail -n 12 "$LAB_HOME/events.log"
```

- `source/` chứa tệp thường và thư mục. Công cụ không nhận liên kết hay tệp thiết bị. `init` tạo 5 tệp mẫu, trong đó có bản sao của `/etc/os-release`. Công cụ không tự sao lưu toàn bộ `/etc` hay ổ đĩa.
- `repo/snap-.../` chứa `data.tar.gz` và `SHA256SUMS`. Mã phiên bản theo UTC. Lệnh `list` sắp từ cũ đến mới. Kiểm tra riêng bản định lấy bằng `verify ID`.
- `recovered/` chỉ nhận đích chưa có. Đặt tên bắt đầu bằng chữ cái ASCII hoặc chữ số, tối đa 64 ký tự, có thể dùng thêm dấu gạch dưới, dấu chấm và dấu gạch ngang. Lệnh `restore ID TEN` luôn xác minh lại gói trước khi giải nén. Không thay trực tiếp tệp đang dùng.
- `events.log` ghi theo UTC, còn lịch `OnCalendar` dùng giờ địa phương của máy. Lịch đo cách nhau khoảng 5 phút. CPU chỉ lấy mẫu trong khoảng 1 giây.
- Chỉ dùng kho tự tạo, do tài khoản hiện tại kiểm soát. Mã SHA-256 không phải chữ ký và không mã hóa dữ liệu. Bài mẫu không bảo vệ được trước người có quyền thay cả gói và tệp băm. Không dùng để giải nén gói lạ.

## Tham số

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `LAB_HOME` | `~/ubuntu-lab-data` | Kho thực hành riêng. Thư mục cha phải có sẵn khi init. |
| `KEEP` | 7 | Số phiên bản gần nhất cần giữ, từ 1 đến 365. Bản cũ có vấn đề sẽ được giữ để kiểm tra. |
| `RESERVE_MIB` | 16 | Dung lượng dự phòng ngoài kích thước nguồn, tính theo MiB. |
| `CPU_LIMIT`, `RAM_LIMIT` | 85 | Cảnh báo khi từng chỉ số từ 85% trở lên. |
| `DISK_LIMIT` | 90 | Cảnh báo theo phân vùng của kho. |
| `MAX_AGE_H` | 26 | Tuổi tối đa tính từ thời điểm sửa SHA256SUMS, theo giờ. |

Ví dụ kiểm tra cảnh báo tài nguyên trên kho đã có bản sao

```bash
CPU_LIMIT=0 RAM_LIMIT=0 DISK_LIMIT=0 bash lab.sh monitor
echo "$?"
```

Các mã chính gồm 0 khi hoàn thành, 1 khi không đủ điều kiện thao tác, 2 khi giám sát phát hiện bất thường, 3 khi gói không qua kiểm tra, 64 khi tham số sai và 75 khi khóa bận. Lỗi lệnh ngoài có thể có mã khác. `WARN prune_skipped` báo công cụ đã bỏ qua việc dọn một bản cũ bất thường. Trong trường hợp này bản mới có thể đã hoàn thành và lệnh backup vẫn trả 0.

## Kích hoạt lịch thật, nếu cần triển khai

Đây là bước tùy chọn. Các script demo, kiểm thử và đo ở trên không thực hiện bước này. Chỉ dùng khi thư mục chứa mã là `~/ubuntu-lab`, kho mặc định dành riêng cho bài này và chưa có đơn vị `ulab-*` trùng tên. Trước tiên hãy xem nội dung thư mục `systemd/`.

```bash
cd ~/ubuntu-lab
unset LAB_HOME
bash lab.sh init
bash lab.sh backup
mkdir -p ~/.config/systemd/user
cp -n systemd/ulab-* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now ulab-backup.timer ulab-monitor.timer
systemctl --user list-timers --all 'ulab-*'
```

`init` chỉ chạy khi tạo kho mới. Nếu một lệnh báo lỗi, hãy kiểm tra trước khi tiếp tục. `cp -n` không thay các tệp cùng tên. Bản cài đặt mẫu chỉ sao lưu nội dung của `~/ubuntu-lab-data/source`. Mỗi lượt thành công có thể dọn các phiên bản cũ hợp lệ theo biến `KEEP`. Lịch người dùng cần trình quản lý systemd hoạt động. Khi máy hoặc WSL đã tắt, dữ liệu không được chụp tại thời điểm đã hẹn. `Persistent=true` chỉ hỗ trợ chạy bù khi bộ hẹn giờ lịch được kích hoạt trở lại.

Kiểm tra và dừng hai bộ hẹn giờ khi không cần nữa

```bash
journalctl --user -u ulab-backup.service -u ulab-monitor.service -n 30
systemctl --user disable --now ulab-backup.timer ulab-monitor.timer
```

Lệnh dừng không xóa kho. Cấu hình mặc định không gửi cảnh báo qua mạng, không ghi ảnh phân vùng, không sao lưu nhất quán cơ sở dữ liệu đang hoạt động và không hứa phục hồi mọi siêu dữ liệu Linux. Hãy thử khôi phục trên bản mẫu trước khi thiết kế phương án riêng cho dữ liệu thật.

## Đối chiếu số liệu

| Tệp | Nội dung |
| --- | --- |
| `evidence/environment.txt` | Phiên bản công cụ, môi trường và mã SHA-256 của 18 tệp thực hành Linux. |
| `evidence/demo.txt` | Hai mốc sao lưu, lỗi kiểm tra gói B, mã băm của hai tệp site.conf. |
| `evidence/tests.txt` | 22 ca chức năng T01 đến T22. |
| `evidence/integration.txt` | 12 ca tích hợp T23 đến T34. |
| `evidence/web.txt` | 5 lượt Nginx tự động, hai mã băm và số mili giây mỗi lượt. |
| `evidence/incident.log` | Nhật ký của lượt Nginx thứ nhất, dùng trong bảng giám sát và trang phát lại. |
| `evidence/timers.txt` | Xác minh tệp cấu hình và hai lần hẹn giờ tạm thời. |
| `evidence/retry.txt` | Kiểm tra thử lại khi có xung đột khóa. |
| `evidence/benchmark.csv` | 15 lượt đo gốc, 5 lượt cho mỗi bộ dữ liệu. |

Các tệp trong `evidence/` ghi lại những lần thử riêng. Bảng mã băm của 18 tệp trong `evidence/environment.txt` thuộc phiên bản ngày 12/12/2026. Để kiểm tra toàn bộ mã nguồn, tài nguyên và bằng chứng của bản vừa tải, chạy lệnh sau tại thư mục gốc.

```bash
sha256sum -c SHA256SUMS
```
