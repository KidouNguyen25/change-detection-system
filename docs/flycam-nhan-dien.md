# Flycam: nhận diện rừng và đếm tán từ một ảnh

Tài liệu này ghi kết quả khảo sát và cách làm của job `flycam` (mã trong `cds/flycam/`). Ngày đo: 2026-11-10.

## 1. Phạm vi và chỗ lệch với ADR-0010

ADR-0010 và SRS 4.2 định nghĩa flycam là so hai ảnh, tự khớp, báo tăng và mất cây theo pixel. Yêu cầu mới là nhận diện và đếm cây trên từng ảnh riêng, tải nhiều ảnh một lần, mỗi ảnh có tên và có tệp khung bao. Bản này làm theo yêu cầu mới. Chưa có phần so hai ảnh và tự khớp. ADR-0010, SRS 4.2 và `docs/test-cases.md` (TC-FLY) chưa được sửa. Cần quyết định có sửa, thay hay thêm ADR mới.

## 2. Dữ liệu thử

Hai ảnh flycam do người hướng dẫn đưa, 2000 x 1498 điểm ảnh, JPEG, không EXIF, không tọa độ, không độ cao. Chụp xiên, ống kính mắt cá có tối góc, nhiều sương. Có rừng ngập mặn dày, dải cây trồng thưa theo hàng trên bãi bùn, ao nuôi, nước đục. Chưa có nhãn, nên mọi số tán dưới đây chưa được đối chiếu với số đếm tay. Ảnh mẫu không nằm trong git.

## 3. So sánh phương pháp

Đo trên CPU, máy phát triển Windows 11, không dùng GPU. RAM là đỉnh tiến trình.

| Phương pháp | Ảnh 5 | Ảnh 6 | RAM đỉnh | Thời gian mỗi ảnh | Kết luận |
|---|---|---|---|---|---|
| (a) ExG + Otsu + đỉnh xanh + watershed (`cds/flycam`) | phủ xanh 23,8 %, 60 tán vùng gần | phủ xanh 34,7 %, 105 tán vùng gần | 207 MB (2000 px), 406 MB (4000 x 2996 px) | 1,5 đến 1,7 s (2000 px), 3,0 s (4000 x 2996 px) | Dùng được cho phủ xanh và mật độ tương đối. Tách được tán ở vùng gần ống kính khi tán rời nhau. Chưa kiểm số tán |
| (b) DeepForest 2.1.0, zero-shot, patch 400, cỡ ảnh gốc | 17 khung (10 ở vùng gần) | 124 khung (64 ở vùng gần) | 1,0 GB | 70 s (ảnh 5), 74 s (ảnh 6), tải model 73 đến 162 s | Không dùng được |
| (b) cùng model, ảnh thu nhỏ 0,5 lần | không chạy | 7 khung (0 ở vùng gần) | 0,98 GB | 18 s | Không dùng được |
| (b) cùng model, ảnh phóng 1,5 lần | không chạy | 71 khung (18 ở vùng gần) | 1,03 GB | 195 s | Không dùng được |
| (c) Model phân đoạn nhỏ chạy ONNX | chưa thử | chưa thử | | | Không tìm thấy model có sẵn cho ảnh xiên rừng ngập mặn. Chưa tải gì |
| (d) MobileSAM, tự phân vùng toàn vùng gần (16 và 32 điểm mỗi cạnh) | 9 mặt nạ, 1 sau lọc | 12 và 18 mặt nạ, 4 và 5 sau lọc | 2,8 đến 2,9 GB | 60 s (16 điểm), 233 đến 240 s (32 điểm) | Không dùng được: mặt nạ nằm trên vệt bùn, không có mặt nạ tán cây |
| (d) MobileSAM, nhắc bằng 107 đỉnh xanh của phương pháp (a) | không chạy | 1 mặt nạ phủ gần hết rừng (diện tích trung vị 354 976 điểm ảnh trên vùng 1,2 triệu) | 0,8 GB | 2,4 s mã hóa, 35 s tổng | Không dùng được: không tách từng cây |

Ghi chú về (a): hai số phủ xanh khác nhau chút giữa bản thử nhanh (24,7 và 39,0 %) và bản trong `cds/flycam` (23,8 và 34,7 %) vì bản trong sản phẩm bỏ vùng xanh nhỏ hơn `min_pixels` và bỏ góc tối. Số tán gần như không đổi khi ảnh to gấp đôi (105 và 106), vì cỡ lọc tính theo bề ngang ảnh.

Ghi chú về (b):

- Khung rải rác, bỏ sót phần lớn tán ngay cả ở dải cây trồng theo hàng. Vùng gần ống kính ảnh 6 nhìn bằng mắt có từ khoảng 100 tán trở lên, model chỉ ra 64 khung.
- Có khung sai trên lưới chắn và đất trống. Kích thước khung không theo kích thước tán.
- Số khung đổi rất mạnh theo cỡ ảnh (124, 7, 71), nên không có cỡ nào đáng tin.
- Model huấn luyện trên ảnh nhìn thẳng xuống ở độ phân giải khoảng 10 cm. Ảnh xiên không khớp giả định này.
- Cần PyTorch (torch CPU 458 MB trên đĩa) và tệp trọng số 123 MB, quá nặng cho VPS 6 GB RAM, trống dưới 1 GB.

Ghi chú về (d): MobileSAM chạy trên vùng gần ống kính (40 % dưới ảnh, 2000 x 600), ở chế độ tự phân vùng với bộ lọc xanh (ExG trung bình trên 0,05) và diện tích 300 đến 15 000 điểm ảnh. Ở chế độ nhắc bằng điểm, lấy mặt nạ nhỏ nhất trong ba mặt nạ SAM trả về cho mỗi điểm. Cả hai đều coi cả tán rừng liền khối là một đối tượng. Thử trên một cấu hình mỗi chế độ, chưa chỉnh ngưỡng sâu hơn. Nguồn: kho ChaoningZhang/MobileSAM, trọng số `mobile_sam.pt` 40,7 MB, Apache-2.0.

Nguồn và giấy phép: DeepForest 2.1.0 (thư viện `deepforest`, kho weecology/DeepForest) và trọng số `weecology/deepforest-tree` trên Hugging Face. Giấy phép là MIT theo hiểu biết lúc viết, cần kiểm lại trên trang model trước khi đưa vào sản phẩm. DeepForest không được đưa vào sản phẩm nên không nằm trong `pyproject.toml`.

## 4. Đầu ra của job flycam

Với mỗi ảnh:

- Tỉ lệ phủ xanh, %. Đáng tin để so các ảnh của cùng một khu, cùng điều kiện sáng.
- Bản đồ mật độ phủ xanh tương đối, lưới 32 cột. Không có đơn vị diện tích.
- Số tán và khung bao, chỉ ở vùng gần ống kính (từ 60 % chiều cao ảnh trở xuống). Ghi rõ là ước lượng, không đổi ra diện tích, không phải số cây của cả ảnh.
- Ảnh PNG chồng lớp và tệp JSON khung bao, đặt tên theo tên ảnh.

Chi tiết trường và tên tệp: `docs/api-specification.md` mục 6.

Hệ thống không báo số cây tuyệt đối cho cả ảnh vì ba lý do: tán dày dính nhau, ảnh xiên làm kích thước tán đổi theo khoảng cách, và ảnh không có độ cao hay kích thước điểm ảnh để đổi ra mật độ trên diện tích.

## 5. Cách làm và giới hạn

1. Chỉ số xanh ExG = 2g - r - b trên màu đã chuẩn hóa. Ngưỡng Otsu, nhưng không thấp hơn 0,03 để ảnh không có cây không bị gọi là có cây.
2. Bỏ điểm tối (góc ống kính) và vùng xanh nhỏ hơn `min_pixels`.
3. Đỉnh xanh cục bộ trên ExG đã làm mờ, rồi watershed trong vùng xanh gần ống kính. Khung bao là hình vuông quanh tâm vùng, có cạnh bằng đường kính tương đương.
4. Cỡ làm mờ và khoảng cách tối thiểu giữa hai đỉnh tính theo bề ngang ảnh, giả định tán cỡ 3 % bề ngang ảnh. Ảnh chụp ở độ cao khác, tán to hay nhỏ hơn nhiều, sẽ đếm lệch.
5. Ảnh lớn hơn 3000 điểm ảnh ở cạnh dài được thu nhỏ khi xử lý. Khung được quy về tọa độ ảnh gốc. Ảnh trên 100 triệu điểm ảnh bị từ chối.

Chưa kiểm chứng:

- Số tán chưa so với đếm tay. Ước lượng bằng mắt trên một vùng nhỏ của ảnh 6 cho thấy cùng bậc (vài chục tán mỗi vùng 600 x 400 điểm ảnh, ngoại suy cho vùng gần khoảng 100 đến 150 tán, thuật toán ra 105), nhưng đây không phải phép kiểm.
- Chưa thử ảnh nhiều sương, ngược sáng, ảnh chụp thẳng xuống, ảnh có cây ở dải thưa và ảnh nhiều loài.
- Chưa đo trên VPS thật. Số RAM ở trên đo trên máy phát triển. Peak 406 MB cho ảnh 12 MP gồm cả bước giải nén JPEG.

## 6. Hướng thay thế đã làm: model phát hiện tinh chỉnh

Sau khi các model có sẵn không dùng được, hướng được chọn là tinh chỉnh YOLO11 trên nhãn riêng, huấn luyện trên Kaggle, chạy ONNX trên VPS. Nghiên cứu chọn model và quy trình: `docs/flycam-huan-luyen.md`. Phần suy luận (`cds/flycam/phat_hien.py`) và công cụ gán nhãn (`tools/gan_nhan`) đã có. Chưa có nhãn nên chưa có model thật.

## 7. Dữ liệu cần để đi tiếp

- Nhãn tán cây do người dùng hoặc người hướng dẫn gán, ít nhất vài trăm tán trên chục ảnh, đủ vùng gần ống kính, tán thưa và tán dày. Có nhãn mới đo được sai số đếm và mới tinh chỉnh được model nhỏ (mốc 4, chưa làm).
- Nếu muốn có số cây trên diện tích: độ cao bay và thông số camera, hoặc ít nhất một vật có kích thước biết trước trong ảnh.
- Quyết định về ADR-0010 (mục 1).
