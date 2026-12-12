# Bảy hoạt cảnh cho bài trình chiếu

Các tệp GIF đã dựng sẵn nằm ngay ở thư mục cha. Có thể mở trực tiếp trong trình duyệt, hoặc chèn bằng Insert → Pictures rồi chạy Slide Show. Ảnh tĩnh xem trước có thể chỉ hiện một khung.

| Mã cảnh | GIF | Slide | Ý nghĩa |
| --- | --- | --- | --- |
| 0 | 01-server.gif | 1 | Máy chủ và chu kỳ sao lưu |
| 1 | 02-backup.gif | 3 | Di chuyển dữ liệu qua các bước sao lưu |
| 2 | 03-timer.gif | 5 | Lịch tự động và lấy mẫu định kỳ |
| 3 | 04-checksum.gif | 7 | Đối chiếu gói A và gói B |
| 4 | 05-restore.gif | 9 | Phục hồi trang web từ kho |
| 5 | 06-mirror.gif | 11 | Sao chép sang hệ thống tệp thứ hai |
| 6 | 07-storage.gif | 15 | Các phiên bản được lưu trong kho |

## Dựng lại

Chỉ cần thực hiện khi muốn đổi vật liệu, góc nhìn hoặc chuyển động. Mã GLSL trong `sleek.glsl` mô tả hình học 3D bằng trường khoảng cách, ánh sáng và chuyển động theo pha. `ray.py` dựng từng khung qua ModernGL, `pack-gifs.py` dùng FFmpeg tạo bảng màu rồi ghi GIF lặp vô hạn. Chuyển động minh họa khái niệm, không đo thông lượng hay thời gian đáp ứng. Phần thực hành sao lưu và giám sát không cần thư viện đồ họa.

Máy dựng cần Python, trình điều khiển đồ họa tạo được ngữ cảnh OpenGL 3.3, FFmpeg trong PATH và hai thư viện Python. Bản có sẵn đã dựng trên Windows với OpenGL. Chạy lệnh trong thư mục này ở môi trường Python riêng. Với Linux không có phiên đồ họa, việc tạo ngữ cảnh mặc định có thể cần cấu hình EGL tương thích trước khi chạy.

```bash
python -m pip install moderngl Pillow
python ray.py full 0,1,2,3,4,5,6
python pack-gifs.py 0,1,2,3,4,5,6
```

Chạy riêng `python ray.py full 3` rồi `python pack-gifs.py 3` để dựng lại cảnh hai ổ đĩa. Khung PNG và GIF mới được đặt tại `sleek/` bên trong thư mục mã dựng. Tệp đã có tại vị trí kết quả này có thể bị thay. Các GIF cung cấp sẵn ở thư mục cha được giữ nguyên. Mỗi GIF có 60 hoặc 75 khung, mỗi khung 60 ms. Màu sắc và dung lượng có thể khác tùy GPU và phiên bản bộ mã hóa.
