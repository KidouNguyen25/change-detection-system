# Trạng thái dự án

Ngày cập nhật 2026-11-11. Tài liệu ghi những gì đã có, đã kiểm chứng đến đâu, các yêu cầu từ thầy, việc còn mở và những điều người mới vào dự án dễ vấp. Thiết kế nằm ở [SRS](srs.md) và [SAD](sad.md), tài liệu này ghi thực tế.

## 1. Đã có trong `main`

| Phần | Nội dung | Tài liệu |
|---|---|---|
| Backend | FastAPI, hàng đợi trong PostgreSQL (`FOR UPDATE SKIP LOCKED`), worker chạy tính toán trong tiến trình con (`spawn`) để lỗi nặng không làm sập máy chủ | [SAD](sad.md), [ADR-0004](adr/0004-hang-doi-trong-postgresql.md) |
| UAV | Thuật toán 1.1, 4 lớp, đăng ký lệch cục bộ, sửa sáng theo vùng, nhận ảnh hệ độ và lưới xoay | [ADR-0009](adr/0009-phan-lop-bien-dong.md) |
| Flycam | Job nhiều ảnh, mỗi ảnh một lượt: phủ xanh, mật độ tương đối, khung bao tán gần ống kính. Model ONNX tùy chọn | [Nhận diện flycam](flycam-nhan-dien.md), [Huấn luyện](flycam-huan-luyen.md) |
| Tài khoản | Đăng nhập bằng cookie, tạo tài khoản bằng CLI, đổi mật khẩu trên web, giới hạn tốc độ đăng nhập | [API](api-specification.md) |
| Khóa API | Mỗi người tối đa 10 khóa, dạng `cds_` + 40 ký tự, chỉ lưu băm SHA-256, gửi bằng `Authorization: Bearer` | [API mục 8](api-specification.md) |
| Client | `client/cds_client.py`, một tệp, chỉ dùng thư viện chuẩn: `submit`, `status`, `list`, `wait`, `download`, `delete` | Đầu tệp |
| Web | Hash-routed, vanilla JS: Việc, Phân tích, Hồ sơ (quản lý khóa API, đổi mật khẩu) | `web/` |
| Công cụ | `tools/danh_gia_uav.py` (đo thuật toán), `tools/gan_nhan/index.html` (gán nhãn tán cây), `tools/kaggle/huan_luyen.py` (huấn luyện YOLO11) | Đầu mỗi tệp |

TBU, Sentinel-2/Earth Engine và danh mục tỉnh/huyện không thuộc phạm vi nghiệm thu bản này. HTTPS, triển khai VPS, tạo tài khoản quản trị trên VPS và các quyết định public-release nằm ngoài phần thay đổi mã; xem checklist gửi Boss.

**Chú ý:** SRS, SAD, test cases, test plan, release note và API specification đã được cập nhật theo mã hiện tại. Các số liệu năm lớp trong ADR-0009 vẫn lỗi thời. CLI thật: `serve`, `create-user`, `key create|list|revoke`, `init-db`.

## 2. Mức kiểm chứng

**Kiểm thử tự động:** Mốc nghiệm thu giai đoạn 3 là 96 test qua, 0 bỏ qua (`tests_cds`, `client`) với PostgreSQL thật. Cách chạy ở mục 6.

**Thuật toán UAV 1.1: chỉ kiểm bằng kịch bản giả lập, chưa kiểm thực địa.**

- Khung `tools/danh_gia_uav.py` dùng kết cấu ảnh thật làm nền, cấy biến động đã biết và tạo nhiễu giả lập; mỗi kịch bản có bản đối chứng không cấy. Đây không phải ảnh biến động có nhãn thực địa.
- Hồi quy bốn lớp gồm 6 kịch bản và 12 lượt, cùng ảnh nguồn, dưới hai cấu hình:

  | `CDS_SO_O_TOI_DA` | Sai số diện tích lớn nhất, chuẩn nghiêm | RAM đỉnh mỗi tiến trình | Thời gian mỗi kịch bản có cấy |
  |---:|---:|---:|---:|
  | 16.000.000 ô (mặc định) | 23,13% (`tong_hop`) | 450 MB | 21,3–23,2 giây |
  | 4.000.000 ô | 4.803,26% (`bong`, lớp 3; chuẩn 70,4 m², tìm 3.450,9 m²) | 323 MB | 7,0–21,1 giây |

  Ở mức 4 triệu ô, nhiều mảng nhỏ không đặt được; sai số cực đại tăng 4.780,13 điểm phần trăm. Mục tiêu 3–4% **chưa đạt** ở cả hai cấu hình. Báo cáo chi tiết: `tmp/raz-danh-gia-uav-20261110/bao-cao.md`, `tmp/raz-danh-gia-uav-20261111-4m/bao-cao.md` và các tệp `.json`.
- Hai ngưỡng chỉnh theo giả lập: `doi_xanh_lop3 = 2.5` (độ đổi xanh tối thiểu để thành lớp 3) và `sigma_sang_m = 10` (độ trơn hệ số sửa sáng). Chưa kiểm trên cặp ảnh thật.
- Hệ thống hiện dùng bốn lớp. Các số liệu hồi quy năm lớp trước đây trong ADR-0009 đã lỗi thời, không dùng làm kết quả nghiệm thu.
- RAM/thời lượng benchmark là số đo cục bộ, không đại diện cho VPS; ở cấu hình 4 triệu ô RAM đỉnh giảm từ 450 MB xuống 323 MB nhưng sai số tăng như bảng trên. Chi tiết ở [VPS](trien-khai-vps.md).
- Mặc định `so_o_toi_da = 16_000_000`; cấu hình VPS `CDS_SO_O_TOI_DA=4000000` giảm RAM cục bộ nhưng trong hồi quy này làm sai số tăng mạnh. Không dùng cấu hình thấp hơn cho nghiệm thu khi chưa kiểm chứng trên dữ liệu yêu cầu.
- Ảnh khác kích thước, khác hệ toạ độ: thuật toán nắn về lưới chung. Hai ảnh khác độ phân giải quá nhiều thì báo lỗi "độ phân giải quá khác". Chưa thử cặp ảnh thật khác kích thước.

**Flycam:** chưa kiểm chứng trên ảnh thực địa hoặc so với đếm tay; không tuyên bố độ chính xác hay số cây thực địa đã đạt. Chi tiết ở [Nhận diện flycam](flycam-nhan-dien.md).

## 3. Tính năng ngoài phạm vi

TBU, Sentinel-2/Earth Engine và danh mục tỉnh/huyện không được tính là tính năng nghiệm thu trong bản này. Không có số liệu kiểm thử hoặc tuyên bố nghiệm thu nào dựa trên các tính năng đó.

## 4. Yêu cầu và phản hồi từ thầy

| Nội dung | Tình trạng |
|---|---|
| Tạo khóa API cho từng người và client cho người dùng | Đã làm, nằm trong `main`, chưa lên VPS |
| Ưu tiên nâng chất lượng nhận diện của so sánh UAV | Đã làm thuật toán 1.1 trên dữ liệu giả lập. Cần dữ liệu thật |
| Thử model chạy trên VPS để nhận diện rừng và đếm cây từ ảnh flycam | Đã thử, chọn hướng tinh chỉnh YOLO11, chạy ONNX. Cần nhãn |
| Sentinel-2 để thầy tự phát triển | Ngoài phạm vi nghiệm thu bản này |
| Thử hai ảnh khác kích thước, xem khung đỏ có nhận đúng không | Chưa làm. Nếu "khung đỏ" là khung bao tán thì thuộc job flycam, chưa có trên VPS. Nếu là vùng biến động thì thuộc job UAV. Cần hỏi lại thầy |
| Hệ thống có cần theo EPSG nào không | Không. Cần ảnh GeoTIFF có toạ độ và CRS, 3 kênh R, G, B. Ảnh hệ độ (WGS84) tự đổi sang UTM, hai ảnh khác hệ tự nắn về một lưới. Lỗi khi ảnh không có toạ độ hoặc hai ảnh không chồng lên nhau |
| Thêm nút xóa dữ liệu, vì người dùng tải nhiều ảnh là sập | Có **Xóa việc** cho từng việc; thư mục ảnh đầu vào được xóa sau khi job `done` và được giữ khi `failed`. Chưa có xóa hàng loạt, hạn mức theo người hoặc tự xóa kết quả cũ |
| Hỏi cách chạy trên server (bat hay gì), cách dừng, chạy, khởi động lại | Đã trả lời, ghi ở [VPS](trien-khai-vps.md) |
| Việc UAV báo "Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu." | Worker ghi traceback vào `server.log`; kiểm tra log và RAM nếu gặp lỗi. Xem [VPS mục 8](trien-khai-vps.md) |

## 5. Việc còn mở

Việc cần người quyết định hoặc làm tay:

1. Đưa bản mới lên VPS ([VPS mục 4](trien-khai-vps.md)).
2. Tạo tài khoản quản trị mới trên VPS và vô hiệu hóa `Administrator`. Quyết định giữ hay tắt GeoServer. Thêm HTTPS.
3. Đổi khóa API Stitch đã lộ trong chat và terminal.
4. Trả lời 6 câu hỏi trong [kế hoạch public](public-release-plan.md): quyền công khai, giấy phép, tên repo, quyền dùng ảnh trong repo, ai duy trì Sentinel-2, tác giả mã prototype.
5. Gán nhãn tán cây rồi huấn luyện model flycam trên Kaggle ([Huấn luyện](flycam-huan-luyen.md)).
6. Kiểm thuật toán UAV trên cặp ảnh thật có điểm kiểm tra thực địa.

Việc kỹ thuật nhỏ, chưa làm:

- Kiểm chứng độ chính xác UAV trên ảnh thực địa có giải đoán; hồi quy giả lập chưa đạt mục tiêu 3–4%.
- Kiểm chứng flycam trên dữ liệu thực địa và so sánh với đếm tay.
- Đo thời lượng/RAM trên VPS sau khi triển khai.
- Xem xét xóa hàng loạt hoặc hạn mức dữ liệu nếu bên yêu cầu chốt.

`sentinel2/` và `.vscode/` không thuộc phạm vi commit. [Kế hoạch public-release](public-release-plan.md) là checklist chờ Boss quyết định.

## 6. Dựng môi trường phát triển và chạy test

```bash
uv sync
```

Test cần PostgreSQL. Bật Docker Desktop (kiểm tra `docker info` có phần Server), rồi:

```bash
CDS_DB_PORT=5433 docker compose up -d db
```

```bash
CDS_DATABASE_URL=postgresql://cds:cds@localhost:5433/cds uv run pytest tests_cds client -q
```

Không có DB thì 17 test bị bỏ qua mà không báo lỗi, kết quả "xanh" khi đó chưa đủ. Chạy toàn bộ mất khoảng 75 giây.

Vấn đề đã gặp:

- Docker Desktop thỉnh thoảng tắt hoặc hỏng `engine.sock` (`dockerDesktopLinuxEngine` không tìm thấy). Khởi động lại Docker Desktop, chờ `docker info` ra phiên bản Server.
- Ảnh container cần `libexpat1`, `libgl1`, `libglib2.0-0` (đã có trong `Dockerfile`).
- `cds create-user` dùng `getpass`, treo khi pipe mật khẩu trên Windows. Chạy tương tác.
- Web nhớ tệp JS trong bộ nhớ đệm. Sau khi sửa `web/`, nạp lại bằng Ctrl+F5.
- `docker-compose.yml` ánh xạ DB ra cổng `${CDS_DB_PORT:-5432}`. Dùng 5433 để không đụng PostgreSQL có sẵn trên máy.

## 7. Quy ước

- API: tên trường tiếng Anh `snake_case`, thông báo lỗi tiếng Việt dạng `{"error": "..."}`. Mã nội bộ đặt tên tiếng Việt không dấu ([ADR-0007](adr/0007-ngon-ngu-api.md)).
- Khóa API không quản lý được khóa khác (`/api/keys` chỉ nhận cookie). Khi có tiêu đề `Authorization` thì bỏ kiểm tra Origin.
- Tài liệu và thông báo cho người dùng viết tiếng Việt, có dấu. Không đưa mật khẩu, khóa, địa chỉ IP vào tài liệu.
- Commit: không có dòng `Co-Authored-By`, không nhắc công cụ AI trong commit, mã hay chú thích. Không đưa `.claude/`, `.codex/`, `.gemini/` vào repo. Kiểm tra `git status` trước mỗi commit, không dùng `git add .` hay `git add -A`.
- `tmp/` và `data/` bị `.gitignore`. Script VPS, mockup và bản đóng gói zip nằm ở `tmp/`, không thuộc repo.

## 8. Trạng thái git

Trạng thái thay đổi theo từng commit; dùng `git status --short` và `git log --oneline` để xem working tree và lịch sử hiện tại. Không đưa `.vscode/`, `sentinel2/` hoặc thư mục công cụ cá nhân vào commit.
