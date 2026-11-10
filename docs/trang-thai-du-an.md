# Trạng thái dự án

Ngày cập nhật 2026-11-10. Tài liệu ghi những gì đã có, đã kiểm chứng đến đâu, các yêu cầu từ thầy, việc còn mở và những điều người mới vào dự án dễ vấp. Thiết kế nằm ở [SRS](srs.md) và [SAD](sad.md), tài liệu này ghi thực tế.

## 1. Đã có trong `main`

| Phần | Nội dung | Tài liệu |
|---|---|---|
| Backend | FastAPI, hàng đợi trong PostgreSQL (`FOR UPDATE SKIP LOCKED`), worker chạy tính toán trong tiến trình con (`spawn`) để lỗi nặng không làm sập máy chủ | [SAD](sad.md), [ADR-0004](adr/0004-hang-doi-trong-postgresql.md) |
| UAV | Thuật toán 1.1, 4 lớp, đăng ký lệch cục bộ, sửa sáng theo vùng, nhận ảnh hệ độ và lưới xoay | [ADR-0009](adr/0009-phan-lop-bien-dong.md) |
| Flycam | Job nhiều ảnh, mỗi ảnh một lượt: phủ xanh, mật độ tương đối, khung bao tán gần ống kính. Model ONNX tùy chọn | [Nhận diện flycam](flycam-nhan-dien.md), [Huấn luyện](flycam-huan-luyen.md) |
| Tài khoản | Đăng nhập bằng cookie, tài khoản tạo bằng CLI | [API](api-specification.md) |
| Khóa API | Mỗi người tối đa 10 khóa, dạng `cds_` + 40 ký tự, chỉ lưu băm SHA-256, gửi bằng `Authorization: Bearer` | [API mục 8](api-specification.md) |
| Client | `client/cds_client.py`, một tệp, chỉ dùng thư viện chuẩn: `submit`, `status`, `list`, `wait`, `download`, `delete` | Đầu tệp |
| Web | Hash-routed, vanilla JS: Việc, Phân tích, Hồ sơ (quản lý khóa API) | `web/` |
| Công cụ | `tools/danh_gia_uav.py` (đo thuật toán), `tools/gan_nhan/index.html` (gán nhãn tán cây), `tools/kaggle/huan_luyen.py` (huấn luyện YOLO11) | Đầu mỗi tệp |

Chưa có: Sentinel-2 (thư mục `sentinel2/` chưa theo dõi, thầy sẽ phát triển), liên kết TBU, danh mục tỉnh huyện, đổi mật khẩu trên web, HTTPS, giới hạn tốc độ đăng nhập, hạn mức dữ liệu.

**Chú ý:** nhiều tài liệu thiết kế (SRS, SAD, ADR, test-cases) viết trước khi có code và còn nhắc TBU, Sentinel-2, danh mục tỉnh huyện, `cds db upgrade`, `cds user create`. Khi lệch với mã nguồn thì mã nguồn đúng. CLI thật: `serve`, `create-user`, `key create|list|revoke`, `init-db`.

## 2. Mức kiểm chứng

**Kiểm thử tự động:** 76 test qua, 0 bỏ qua (`tests_cds`, `client`), kể cả job UAV và flycam qua API và worker. Cách chạy ở mục 6.

**Thuật toán UAV 1.1: chỉ kiểm bằng kịch bản giả lập, chưa kiểm thực địa.**

- Khung `tools/danh_gia_uav.py` lấy một cửa sổ ảnh UAV thật làm "ảnh trước", cấy biến động biết trước để làm "ảnh sau", thêm nhiễu ngày khác (ánh sáng, lệch, mờ, bóng, thủy triều, lệch ghép ảnh), rồi chấm theo diện tích từng lớp. Mỗi kịch bản có bản đối chứng không cấy để đo dương tính giả.
- Kết quả trên các kịch bản giả lập: sai số diện tích theo chuẩn nghiêm từ 8,5 % đến 13,6 %, theo chuẩn gộp 23,1 %. Chưa đạt mục tiêu dưới 3 đến 4 %.
- Hai ngưỡng chỉnh theo giả lập: `doi_xanh_lop3 = 2.5` (độ đổi xanh tối thiểu để thành lớp 3) và `sigma_sang_m = 10` (độ trơn hệ số sửa sáng). Chưa kiểm trên cặp ảnh thật.
- Gộp lớp từ prototype 5 lớp sang 4 lớp (tăng rất tốt thành lớp 1, mất hẳn thành lớp 2, tăng tốt và suy giảm thành lớp 3) khớp chú giải nhưng chưa kiểm thực địa. Cần bảng giải đoán mù ngoài thực địa (REQ-UAV-2).
- Số liệu sai số trong ADR-0009 và phần giới hạn của release note là số cũ, tính theo 5 lớp. Chạy lại bằng `tools/danh_gia_uav.py` trước khi dùng làm số nghiệm thu.
- RAM đỉnh khoảng 912 MB. Giới hạn mặc định `so_o_toi_da = 16_000_000` ô. Với VPS trống dưới 1 GB nên hạ xuống 4 đến 6 triệu ô (xem [VPS](trien-khai-vps.md)).
- Ảnh khác kích thước, khác hệ toạ độ: thuật toán nắn về lưới chung. Hai ảnh khác độ phân giải quá nhiều thì báo lỗi "độ phân giải quá khác". Chưa thử cặp ảnh thật khác kích thước.

**Flycam:** số tán chưa so với đếm tay, chưa chạy trên VPS thật, chưa có model huấn luyện. Chỉ phủ xanh, mật độ tương đối và khung bao tán gần ống kính là đáng tin. Không báo số cây tuyệt đối hay chuyển ra diện tích. Chi tiết ở [Nhận diện flycam](flycam-nhan-dien.md).

## 3. Dữ liệu tham chiếu Sentinel-2

Kho `mau_S2` (kho riêng tư của một thành viên nhóm, đọc được bằng `gh`) có nhãn một ngày chụp, 5 lớp: rừng, nước, bùn hoặc đất trống, thực vật khác, đường hoặc nhà. Kèm mô hình ExtraTrees `rf_5lop.joblib`.

- Không có nhãn biến động giữa hai ngày, nên không dùng làm chuẩn sai số biến động. Dùng được để kiểm lớp phủ từng ngày hoặc huấn luyện bộ phân lớp.
- **Không chép dữ liệu hoặc mô hình của kho đó vào repo này.** Quyền sử dụng chưa rõ.

## 4. Yêu cầu và phản hồi từ thầy

| Nội dung | Tình trạng |
|---|---|
| Tạo khóa API cho từng người và client cho người dùng | Đã làm, nằm trong `main`, chưa lên VPS |
| Ưu tiên nâng chất lượng nhận diện của so sánh UAV | Đã làm thuật toán 1.1 trên dữ liệu giả lập. Cần dữ liệu thật |
| Thử model chạy trên VPS để nhận diện rừng và đếm cây từ ảnh flycam | Đã thử, chọn hướng tinh chỉnh YOLO11, chạy ONNX. Cần nhãn |
| Sentinel-2 để thầy tự phát triển | Để trống |
| Thử hai ảnh khác kích thước, xem khung đỏ có nhận đúng không | Chưa làm. Nếu "khung đỏ" là khung bao tán thì thuộc job flycam, chưa có trên VPS. Nếu là vùng biến động thì thuộc job UAV. Cần hỏi lại thầy |
| Hệ thống có cần theo EPSG nào không | Không. Cần ảnh GeoTIFF có toạ độ và CRS, 3 kênh R, G, B. Ảnh hệ độ (WGS84) tự đổi sang UTM, hai ảnh khác hệ tự nắn về một lưới. Lỗi khi ảnh không có toạ độ hoặc hai ảnh không chồng lên nhau |
| Thêm nút xóa dữ liệu, vì người dùng tải nhiều ảnh là sập | Một phần: đã có **Xóa việc** cho từng việc (xóa cả tệp). Ảnh tải lên **không** bị xóa sau khi tính (trái release note), nên đĩa đầy nhanh. Chưa rõ thầy muốn xóa hàng loạt, hạn mức theo người, tự xóa kết quả cũ, hay chỉ xóa ảnh gốc sau khi tính. Cần chốt trước khi làm |
| Hỏi cách chạy trên server (bat hay gì), cách dừng, chạy, khởi động lại | Đã trả lời, ghi ở [VPS](trien-khai-vps.md) |
| Việc UAV báo "Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu." | Chưa rõ nguyên nhân. Nghi hết RAM. Worker chưa ghi lỗi chi tiết. Xem [VPS mục 8](trien-khai-vps.md) |

## 5. Việc còn mở

Việc cần người quyết định hoặc làm tay:

1. Đưa bản mới lên VPS ([VPS mục 4](trien-khai-vps.md)).
2. Tạo tài khoản quản trị mới trên VPS và vô hiệu hóa `Administrator`. Quyết định giữ hay tắt GeoServer. Thêm HTTPS.
3. Đổi khóa API Stitch đã lộ trong chat và terminal.
4. Trả lời 6 câu hỏi trong [kế hoạch public](public-release-plan.md): quyền công khai, giấy phép, tên repo, quyền dùng ảnh trong repo, ai duy trì Sentinel-2, tác giả mã prototype.
5. Gán nhãn tán cây rồi huấn luyện model flycam trên Kaggle ([Huấn luyện](flycam-huan-luyen.md)).
6. Kiểm thuật toán UAV trên cặp ảnh thật có điểm kiểm tra thực địa.

Việc kỹ thuật nhỏ, chưa làm:

- Worker ghi traceback ra `server.log` khi gặp lỗi lạ.
- Hạ `so_o_toi_da` cho VPS.
- Xóa ảnh gốc ngay sau khi tính (đúng với release note), xóa hàng loạt hoặc tự xóa kết quả cũ, nếu thầy chốt.
- Đổi mật khẩu trên web, giới hạn tốc độ đăng nhập.
- Chạy PostgreSQL trong CI để các test DB không bị bỏ qua.

Tệp chưa theo dõi (quyết định giữ hay bỏ): `sentinel2/`, `.vscode/`, `docs/public-release-plan.md`. Tệp đang sửa dở: `tools/gan_nhan/index.html` (thêm nút Bật tự lưu, mới thử trên thư mục giả, chưa commit).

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

- `main` đã đẩy lên GitHub đến `0899cf0` (gộp nhánh UAV và nhánh flycam).
- Hai nhánh cục bộ `claude/uav-compare-de75b9` và `claude/flycam-count-53b216` đã gộp, còn lại cùng hai worktree trong `.claude/worktrees/`. Dọn khi không cần nữa: `git worktree remove <đường dẫn>`, rồi `git branch -d <nhánh>`.
