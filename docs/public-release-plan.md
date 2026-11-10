# Kế hoạch tách dự án sang repo công khai

| Mục | Giá trị |
|---|---|
| Ngày | 2026-11-10 |
| Trạng thái | Kế hoạch. Chưa thực hiện bước nào |
| Mục tiêu | Tách hệ thống thành dự án độc lập, không gọi API của TBU, để phát triển tiếp và công khai |

## 1. Phạm vi

**Giữ lại:** lõi tính biến động UAV (4 lớp), API FastAPI, hàng đợi và worker, PostgreSQL, web, Docker, tài khoản riêng cấp bằng CLI.

**Bỏ:** mọi chỗ gọi hoặc nhắc tới hệ thống TBU, kể cả liên kết tài khoản, đồng bộ danh mục, subdomain của TBU và số liệu khảo sát TBU.

**Để trống cho thầy phát triển:** Sentinel-2. Repo mới chỉ giữ chỗ mở rộng, không có thuật toán.

**Chưa làm trong bản demo, đưa vào lộ trình:** flycam, ảnh hệ độ hoặc lưới xoay, đổi mật khẩu trên web, danh mục tỉnh huyện.

## 2. Việc cần chốt trước khi public

Không bước kỹ thuật nào nên chạy trước khi chốt các mục này.

| # | Câu hỏi | Vì sao |
|---|---|---|
| 1 | Thầy và TBU có đồng ý công khai mã nguồn không | Đề tài thuộc đơn vị, không chỉ của người viết mã |
| 2 | Giấy phép nào (MIT, Apache-2.0, GPL-3.0, hay giữ riêng) | Không có giấy phép thì người khác không được phép dùng |
| 3 | Tên repo và tổ chức chủ sở hữu | Đổi tên sau khi public gây gãy liên kết |
| 4 | Ảnh UAV trong repo (`web/assets/nen-toi.jpg`) có được công khai không | Ảnh có thể là dữ liệu của đề tài. Nếu không chắc thì thay bằng ảnh mô phỏng hoặc bỏ |
| 5 | Ai duy trì phần Sentinel-2 và theo mô hình nào | Cần người nhận trước khi ghi "để trống" |
| 6 | Mã thuật toán prototype do ai viết, có ràng buộc nào không | Quyết định ghi tác giả trong giấy phép |

## 3. Khúc mắc còn lại

| # | Hạng mục | Hiện trạng | Cách xử lý |
|---|---|---|---|
| 1 | Web trên VPS | Chưa chạy. `cdsapp` thiếu quyền batch logon nên tác vụ `CDSWeb` không khởi động | Thêm `cdsapp` vào nhóm Performance Log Users, chạy lại `C:\vps_start.ps1`, kiểm tra `/api/health` |
| 2 | Gộp lớp từ prototype 5 lớp sang 4 lớp | Tăng rất tốt thành lớp 1. Mất hoàn toàn thành lớp 2. Tăng tốt và suy giảm thành lớp 3. Khớp chú giải "Thay đổi trên tán cũ" nhưng chưa kiểm thực địa | Đối chiếu với thầy. Chạy lại sai số, chuẩn bị bảng giải đoán mù (REQ-UAV-2) |
| 3 | Ảnh hệ độ hoặc lưới xoay | Thuật toán từ chối bằng `DataError`, trái REQ-UAV-6 | Chuyển về lưới chuẩn bằng rasterio trước khi tính |
| 4 | Danh mục tỉnh huyện | Web gọi `/api/regions/*`, backend chưa có, ô chọn trống | Đóng gói danh mục tĩnh vào repo (mục 5) |
| 5 | Đổi mật khẩu | Chưa có API và chưa có màn | Thêm `POST /api/auth/password` và form |
| 6 | Giới hạn tốc độ đăng nhập | Chưa có | Thêm giới hạn theo IP và theo tài khoản |
| 7 | Kiểm thử API | 4 test bị bỏ qua khi không có DB, chưa chạy trong CI | Chạy PostgreSQL trong CI |
| 8 | Ảnh 10000 x 10000 trên VPS 6 GB RAM | Có nguy cơ hết bộ nhớ | Đo mức RAM thật, đọc ảnh theo khối, hoặc ghi giới hạn kích thước |
| 9 | HTTPS | Web chạy HTTP trần ở cổng 8765 | Reverse proxy (Caddy hoặc nginx) với chứng chỉ |
| 10 | Mật khẩu admin Windows | `Administrator` từng bị dò hơn 7.000 lần | Tạo admin mới, vô hiệu hoá `Administrator` |
| 11 | Khoá API Stitch | Đã lộ trong chat và terminal | Đổi khoá |
| 12 | `sentinel2/` và `.vscode/` | Chưa theo dõi, chưa rõ nguồn | Quyết định giữ hay bỏ trước khi tách |

## 4. Cách tách repo

Dùng **lịch sử mới**, không lọc lịch sử cũ. Lịch sử hiện có chứa plugin QGIS và các commit tài liệu nhắc TBU. Lọc để xóa sạch thông tin dễ sót, mà một commit lộ ra thì không rút lại được sau khi public.

1. Giữ nguyên repo hiện tại làm bản riêng tư. Gắn tag `private-final` vào commit cuối.
2. Tạo thư mục sạch bằng `git archive HEAD`, giải nén ra thư mục mới.
3. Xóa và sửa theo mục 5 và mục 6.
4. Chạy kiểm tra bí mật (mục 7).
5. `git init`, một commit đầu mô tả ngắn, tạo repo riêng tư trên GitHub, đẩy lên.
6. Rà lại trên GitHub, mời thầy xem.
7. Đổi sang công khai ở bước cuối cùng, sau khi chốt mục 2.

## 5. Gỡ TBU khỏi mã

| Vị trí | Việc |
|---|---|
| `cds/app.py`, trường `tbu_link` của User | Xóa trường |
| `cds/schema.sql` | Không có bảng hay cột nào của TBU. Kiểm lại |
| `web/` | Không có phần TBU. Kiểm lại ô chọn tỉnh huyện |
| Danh mục tỉnh huyện | Thêm `cds/data/regions.json` từ nguồn công khai. Ghi nguồn và ngày lấy trong README. `central_meridian` tính theo bảng VN2000 công khai |
| Đồng bộ nền, tài khoản dịch vụ TBU | Không có trong mã demo. Xóa khỏi tài liệu |
| `docker-compose.yml`, `.env.example` | Kiểm lại, không có địa chỉ hay khoá của TBU |

Xác thực chỉ còn tài khoản riêng. Nếu sau này cần đăng nhập ngoài, thêm OIDC chung (không gắn tên TBU) làm phần mở rộng.

## 6. Làm sạch tài liệu

Số lần nhắc TBU trong tệp đã commit, và việc làm:

| Tệp | Số lần | Việc |
|---|---|---|
| `PLAN.md` | 25 | Không đưa sang. Phần khảo sát TBU (§10) chứa địa chỉ và cấu trúc API nội bộ của TBU. Viết lại một kế hoạch ngắn cho dự án mới |
| `docs/adr/0005-tai-khoan-rieng-lien-ket-tbu.md` | 12 | Viết lại thành "Tài khoản riêng cấp bằng CLI", bỏ phần liên kết |
| `docs/adr/0006-trien-khai-subdomain.md` | 7 | Thay bằng ADR triển khai Docker, HTTPS |
| `docs/adr/0013-tbu-doc-api.md` | 4 | Xóa |
| `docs/srs.md` | 39 | Bỏ yêu cầu liên quan TBU. Đánh số lại |
| `docs/sad.md` | 28 | Bỏ khối tích hợp TBU khỏi sơ đồ |
| `docs/security.md` | 28 | Bỏ rủi ro, kiểm thử TBU. Giữ phần mật khẩu, tệp, tài khoản |
| `docs/api-specification.md` | 18 | Bỏ `auth/tbu/*` và `tbu_link` |
| `docs/test-cases.md`, `erd.md`, `runbook.md`, `release-notes`, `test-plan.md`, `ci.md`, các ADR khác | 1 đến 11 | Rà từng dòng |
| Sentinel-2 | 40 chỗ | Đổi thành "để trống, do thầy phát triển". Giữ ADR-0011 làm ghi chú thiết kế, đánh dấu chưa triển khai |

Quy tắc sửa: tài liệu mô tả cái **có**, không mô tả kế hoạch cũ. Phần nào đã bỏ thì xóa hẳn, không để lại chú thích "đã bỏ TBU".

## 7. Trước khi đổi sang công khai

- Quét bí mật cả cây tệp lẫn lịch sử mới bằng `gitleaks` hoặc `trufflehog`.
- Quét địa chỉ: IP VPS, tên miền TBU, email, tên người trong tài liệu.
- Kiểm tra ảnh trong repo và trong tài liệu: ảnh UAV, ảnh chụp màn hình có tên tài khoản.
- Thêm `LICENSE`, `SECURITY.md` (nơi báo lỗ hổng), `CONTRIBUTING.md` ngắn.
- Mật khẩu mặc định hoặc tài khoản mẫu: không có trong mã. `.env.example` chỉ chứa tên biến.
- Bật quét phụ thuộc (Dependabot) và bảo vệ nhánh `main`.
- Một người khác clone về máy sạch, làm theo README, chạy được demo.

## 8. Cấu trúc repo mới

```
cds/                  mã backend
cds/algorithm/        thuật toán UAV
cds/sentinel2/        để trống: README giải thích điểm mở rộng
cds/data/             danh mục tỉnh huyện
web/                  giao diện
tests_cds/            kiểm thử
docs/                 SRS, SAD, ERD, API, runbook, ADR
Dockerfile, docker-compose.yml, pyproject.toml, LICENSE, README.md, SECURITY.md
```

**Không đưa sang:** plugin `ndvi_change/`, `installer/`, `scripts/package.py`, `tests/` của QGIS, `docker/run_release_test.sh`, `docs/huong-dan-dang-nhap-gee.md`, `sentinel2/sentinel2_dates.js`, thư mục `tmp/`. Plugin và hướng dẫn Earth Engine nằm lại trong repo riêng tư, có tag `v0.1.2`, thầy lấy lại khi phát triển Sentinel-2.

Điểm mở rộng Sentinel-2: `job_type = sentinel2` vẫn nằm trong lược đồ, API trả `501` kèm thông báo rõ. Không viết thuật toán hay giao diện.

## 9. Lộ trình và checklist

| Bước | Việc | Phụ thuộc |
|---|---|---|
| 1 | Chốt 6 câu ở mục 2 | Thầy |
| 2 | Xử lý khúc mắc 1, 4, 5, 6, 7 ở mục 3 | Không |
| 3 | Tách thư mục sạch, gỡ TBU khỏi mã (mục 5) | Bước 1 |
| 4 | Viết lại tài liệu (mục 6) | Bước 3 |
| 5 | Thêm CI: lint, kiểm thử có PostgreSQL | Bước 3 |
| 6 | Quét bí mật, rà ảnh, thêm giấy phép (mục 7) | Bước 4 |
| 7 | Đẩy lên repo riêng tư, mời thầy xem | Bước 6 |
| 8 | Chuyển sang công khai | Thầy đồng ý |

## 10. Rủi ro

- **Lộ thông tin TBU qua lịch sử cũ:** tránh bằng lịch sử mới.
- **Công khai dữ liệu hoặc ảnh của đề tài:** chốt ở mục 2 câu 4.
- **Tách khỏi TBU nhưng người dùng cũ vẫn cần đăng nhập TBU:** bản triển khai ở TBU giữ trong repo riêng tư, hoặc dùng OIDC sau.
- **Sentinel-2 không ai nhận:** ghi rõ trong README là tính năng chưa có, tránh hứa với người dùng.
