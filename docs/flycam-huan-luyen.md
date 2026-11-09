# Flycam: huấn luyện model phát hiện tán cây

Quy trình gán nhãn trên máy cá nhân, huấn luyện trên Kaggle (GPU), chạy trên VPS bằng ONNX Runtime (CPU). Khi chưa cấu hình model, job flycam vẫn chạy bằng thuật toán cổ điển (xem `docs/flycam-nhan-dien.md`).

Model dùng họ Ultralytics YOLO11, giấy phép AGPL-3.0. Phù hợp khi dùng nội bộ. Phát hành rộng thì phải đọc lại điều khoản AGPL hoặc đổi họ model. VPS không cài `ultralytics`, chỉ chạy tệp ONNX bằng `onnxruntime` và mã tiền xử lý, hậu xử lý nằm trong `cds/flycam/phat_hien.py`.

## 1. Gán nhãn

1. Chạy job flycam trên các ảnh cần gán. Tải `<tên>.json` của từng ảnh. Tệp này chứa khung sơ bộ.
2. Trong thư mục `tools/gan_nhan`, chạy `python -m http.server 8767`, mở `http://localhost:8767` bằng Chrome hoặc Edge. Dùng `localhost` vì lưu thẳng vào thư mục cần trình duyệt chạy ở ngữ cảnh an toàn.
3. Bấm "Mở ảnh" chọn các ảnh gốc, rồi "Mở khung sơ bộ" chọn các tệp `<tên>.json` (khớp theo tên tệp ảnh bỏ phần mở rộng). Tệp `.txt` YOLO cũng được nạp.
4. Sửa khung. Kéo trên nền để vẽ khung mới, kéo khung để di chuyển, kéo góc để đổi cỡ, `Del` để xóa, `Ctrl+Z` để hoàn tác, `N` và `P` để đổi ảnh.
5. Bấm "Lưu nhãn", chọn một thư mục. Công cụ tạo `images/` và `labels/` trong đó (nhãn YOLO, một lớp). Chỉ lưu ảnh đã xem hoặc đã sửa.

Nguyên tắc gán, quyết định chất lượng model:

- Gán mọi tán nhìn thấy được trong vùng bạn dùng. Cây không gán sẽ bị model học là nền.
- Vùng quá xa hoặc dính nhau đến mức không tách được thì đừng dùng. Cắt ảnh (bằng công cụ chỉnh ảnh bất kỳ) chỉ giữ vùng bạn gán đủ, rồi gán trên ảnh đã cắt.
- Khung ôm sát tán, theo một chuẩn nhất quán giữa người gán.
- Cần đủ các cảnh: dải cây trồng thưa, rừng dày, mép rừng với bùn, nước, ảnh sương. Cỡ bắt đầu: khoảng 10 ảnh, vài trăm đến một nghìn tán. Đây là ước đoán, kết quả thật quyết định có cần thêm không.
- Từ 5 ảnh trở lên thì chia tập kiểm tra theo ảnh. Dưới 5 ảnh, điểm kiểm tra bị lạc quan.

## 2. Huấn luyện trên Kaggle

1. Nén hai thư mục `images/` và `labels/` vào một dataset riêng tư trên Kaggle.
2. Tạo notebook mới, bật Accelerator GPU và Internet, thêm dataset vừa tạo.
3. Tải `tools/kaggle/huan_luyen.py` lên cùng notebook, chạy:

```
!pip -q install ultralytics onnxslim
!python huan_luyen.py --model yolo11m.pt --epochs 150
```

Script cắt ảnh thành ô 1024 x 1024 chồng lấp 25 % (giữ nguyên độ phân giải, để cây nhỏ không bị thu nhỏ), giữ khoảng 30 % ô không có cây làm mẫu nền, huấn luyện với tăng cường theo tỉ lệ và lật ngang, rồi xuất `best.onnx` (đầu vào 1024 x 1024) và `best.pt`. Tải `best.onnx` từ phần Output.

`--model` chọn cỡ: `yolo11s.pt` nhẹ hơn, `yolo11m.pt` và `yolo11l.pt` chính xác hơn nhưng VPS chạy chậm hơn và tốn RAM hơn. Giới hạn của Kaggle: số giờ GPU mỗi tuần và độ dài phiên, xem trang Kaggle hiện hành.

## 3. Chạy trên VPS

1. Chép `best.onnx` lên VPS, ví dụ `C:\cds\models\tree.onnx`. Bước này làm tay, không thuộc mã trong repo.
2. Cài thư viện: `uv sync --extra model` (thêm `onnxruntime`, khoảng 15 MB).
3. Đặt biến môi trường cho dịch vụ rồi khởi động lại:

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `CDS_FLYCAM_MODEL` | Đường dẫn tệp ONNX. Không đặt thì dùng thuật toán cổ điển | không có |
| `CDS_FLYCAM_CONF` | Ngưỡng điểm tin cậy. Thấp hơn thì ít sót tán hơn, nhiều khung sai hơn | 0.25 |
| `CDS_FLYCAM_FLIP` | Đặt `1` để chạy thêm bản lật ảnh rồi gộp khung. Chậm gấp đôi | tắt |
| `CDS_FLYCAM_SCALES` | Các tỉ lệ phóng ảnh trước khi cắt ô, ví dụ `1,1.5`. Chậm gấp nhiều lần | `1` |
| `CDS_FLYCAM_THREADS` | Số luồng ONNX Runtime | số lõi CPU |

Chỉ bật `FLIP` hoặc `SCALES` khi đã đo trên tập kiểm tra thật và thấy tốt hơn. Trên model thử bằng dữ liệu tổng hợp, bật cả hai làm số khung tăng gần gấp đôi chứ không chính xác hơn.

Khi có model, mỗi ảnh ra thêm `scores` và `total_count` trong `<tên>.json`, và `source` là `model`. Chi tiết: `docs/api-specification.md` mục 6.

## 4. Vòng lặp cải thiện

1. Chạy job trên ảnh mới bằng model vòng 1. Tải `<tên>.json`.
2. Nạp ảnh và khung vào công cụ gán nhãn, sửa khung sai, thêm khung thiếu. Việc này nhanh hơn gán từ đầu.
3. Thêm vào dataset, huấn luyện lại. Lặp hai đến ba vòng.

## 5. Đã đo và chưa kiểm chứng

Đã kiểm thật:

- Pipeline cắt ô, chạy ONNX, gộp khung hoạt động trên model một lớp huấn luyện bằng dữ liệu tổng hợp (yolo11n, ảnh 640): 120/120 vòng tròn được phát hiện. Ảnh 2000 x 1500 mất 2,7 s trên máy phát triển, đỉnh RAM 213 MB. Đây chỉ là kiểm tra đường ống, không đo độ chính xác trên ảnh rừng.
- Script `huan_luyen.py` cắt ô và chia tập đúng (test trong `tests_cds/test_tools.py`) và chạy hết huấn luyện một epoch trên CPU bằng dữ liệu tổng hợp.

Chưa kiểm chứng:

- Độ chính xác trên ảnh rừng ngập mặn thật. Mục tiêu 80 % chỉ biết sau khi có nhãn và huấn luyện.
- Tốc độ và RAM của model cỡ m hoặc l ở ô 1024 trên VPS (6 GB RAM, trống dưới 1 GB, 3 lõi). RAM trống thấp là rủi ro lớn nhất, cần đo thật và có thể phải giải phóng RAM hoặc dùng cỡ s.
- Công cụ gán nhãn chưa thử với ảnh hàng nghìn khung và chưa thử lưu thẳng vào thư mục (hộp thoại chọn thư mục của trình duyệt cần người dùng bấm).
- Hiệu quả của `FLIP` và `SCALES` trên ảnh thật.
