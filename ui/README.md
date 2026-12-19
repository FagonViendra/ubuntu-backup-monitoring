# Mã nguồn giao diện Ubuntu Lab

Hai tệp ở thư mục gốc đã có sẵn ảnh, phông chữ và mã giao diện. Nginx phục vụ `index.html` khi chạy `bash web-demo.sh --step`. Máy chủ `dashboard.py` ghép dữ liệu vào `dashboard.html` khi có yêu cầu từ trình duyệt.

| Cần chỉnh | Tệp nguồn |
| --- | --- |
| Trang Ubuntu Linux | [site/template.html](site/template.html) |
| Bố cục bảng giám sát | [dashboard/template.html](dashboard/template.html), [site.css](dashboard/site.css), [adapt.css](dashboard/adapt.css) |
| Trạng thái, biểu đồ và tương tác | [shared.js](dashboard/shared.js), [visuals.js](dashboard/visuals.js), [actions.js](dashboard/actions.js) |
| Biểu tượng dùng chung | [ubuntu.svg](ubuntu.svg) |
| Mô phỏng tài nguyên | [template.html](simulation/template.html), [style.css](simulation/style.css), [view.js](simulation/view.js) |

Tại thư mục gốc, dùng Python 3 để kiểm tra hai tệp HTML mà không ghi dữ liệu.

```bash
python3 ui/build.py --check
```

Sau khi chỉnh nguồn, chạy `python3 ui/build.py` để ghi lại `index.html` và `dashboard.html`. Lệnh này dùng thư viện chuẩn và tài nguyên đi kèm. Khởi động lại bảng giám sát và chạy phiên Nginx kế tiếp để thấy thay đổi. Tệp `SHA256SUMS` trong gói tải về dùng để đối chiếu bản gốc trước khi chỉnh.

Trang mô phỏng dùng dữ liệu từ [simulation.py](../simulation.py). Chạy `python3 -B simulate.py --export tai-nguyen-moi.html` để tạo bản HTML mới. Lệnh này từ chối ghi đè nếu tệp đích đã tồn tại.

## Tài nguyên

- Ảnh chim cánh cụt do [Freysteinn G. Jonsson](https://unsplash.com/photos/a-penguin-standing-on-top-of-a-pile-of-snow-kswJUjpE_s0) chụp, theo [Unsplash License](https://unsplash.com/license).
- Hai phông chữ trong `site/` dùng một phần bộ ký tự Ubuntu và Ubuntu Mono. Xem [Ubuntu Font Licence](site/Ubuntu-Font-Licence.txt). Nếu muốn tự tạo lại các tệp WOFF2, đặt bản gốc `Ubuntu.ttf` và `Mono.ttf` trong `ui/site/`, cài FontTools và Brotli vào môi trường Python riêng rồi chạy `python3 ui/site/prepare_fonts.py`.
- Phông [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro) kèm giấy phép SIL Open Font License 1.1 trong [fonts.css](dashboard/fonts.css).
