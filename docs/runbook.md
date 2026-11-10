# Runbook - Hệ thống biến động

Phiên bản 0.2, ngày 2026-11-10.

> Mã nguồn đã có (bản 0.2.0). Mục 2 chia cấu hình thành **đang dùng** và **dự kiến**. Biến dự kiến chưa được mã đọc, đặt vào cũng không có tác dụng. Cách chạy trên VPS Windows nằm ở [Triển khai VPS](trien-khai-vps.md). Tình trạng thực tế nằm ở [Trạng thái dự án](trang-thai-du-an.md).

## 1. Yêu cầu

| Thành phần | Yêu cầu |
|---|---|
| Hệ điều hành | Windows hoặc Linux |
| Python | 3.12, quản lý bằng `uv` |
| Docker | Docker Compose, để chạy PostGIS khi phát triển |
| Phần cứng | Vùng 100 ha ở lưới 25 cm dùng tới 16 triệu ô, RAM đỉnh khoảng 912 MB. Máy ít RAM nên giảm số ô tối đa (xem mục 2) |

## 2. Cấu hình

Sao chép `.env.example` thành `.env`. Không commit `.env`. Hệ thống đọc biến môi trường, không tự nạp `.env`: dùng `docker compose` hoặc đặt biến trước khi chạy.

**Đang dùng:**

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `CDS_DATABASE_URL` | `postgresql://cds:cds@localhost:5432/cds` | Chuỗi kết nối PostgreSQL |
| `CDS_DATA_DIR` | `data` | Thư mục dữ liệu |
| `CDS_ROLE` | `all` | `all`, `api` hoặc `worker`. Đặt bằng cờ `--role` của `cds serve` |
| `CDS_CLASS3_ENABLED` | `1` | `0` hoặc `false` thì tắt lớp "Thay đổi trên tán cũ" |
| `CDS_FLYCAM_MODEL` | | Đường dẫn model ONNX cho flycam. Không đặt thì dùng thuật toán cổ điển |
| `CDS_FLYCAM_CONF` | `0.25` | Ngưỡng tin cậy của model |
| `CDS_FLYCAM_SCALES` | `1` | Các tỉ lệ chạy model, ví dụ `1,1.5` |
| `CDS_FLYCAM_FLIP` | | Đặt `1` để thêm lượt chạy ảnh lật |
| `CDS_FLYCAM_THREADS` | tự chọn | Số luồng CPU của ONNX Runtime |

Cờ của `cds serve`: `--host` (mặc định `127.0.0.1`), `--port` (mặc định `8765`), `--role`.

Hằng số trong mã (đổi phải sửa mã): phiên đăng nhập 8 giờ, tải lên tối đa 4 GB mỗi ảnh, flycam tối đa 100 ảnh mỗi việc, ảnh flycam trên 100 triệu điểm ảnh bị từ chối, tối đa 10 khóa API mỗi tài khoản, số ô phân tích tối đa `so_o_toi_da = 16_000_000` trong `cds/algorithm/thuat_toan.py`.

**Dự kiến (chưa có trong mã):** `CDS_LIBRARY_DIRS`, `CDS_HOST`, `CDS_PORT`, `CDS_ALLOWED_ORIGIN`, `CDS_COOKIE_SECURE`, `CDS_SESSION_TTL_HOURS`, `CDS_WORKER_CONCURRENCY`, `CDS_JOB_TIMEOUT_MIN`, `CDS_MAX_UPLOAD_MB`, `CDS_SCAN_INTERVAL_S`, `CDS_SCAN_STABLE_S`, `CDS_MAX_CELLS`, `CDS_TBU_*`, `CDS_EE_*`.

## 3. Cài đặt và khởi động

```bash
uv sync
```

Thêm `--extra model` nếu dùng model ONNX cho flycam.

```bash
docker compose up -d db
```

```bash
uv run cds init-db
```

```bash
uv run cds create-user quantri --admin
```

```bash
uv run cds serve --role all
```

`create-user` hỏi mật khẩu ở dấu nhắc (xem lưu ý ở mục 7). `init-db` tạo bảng, chạy lại nhiều lần không hại.

Web mở tại `http://127.0.0.1:8765/`.

Kiểm tra:

```bash
curl http://127.0.0.1:8765/api/health
```

Kết quả đúng có `"status": "ok"` và `"database": "ok"`.

## 4. Tác vụ thường gặp

### Tạo tài khoản

Lệnh hỏi mật khẩu ở dấu nhắc. Không truyền mật khẩu qua tham số dòng lệnh.

```bash
uv run cds create-user nguyenvana --name "Nguyễn Văn A"
```

```bash
uv run cds create-user quantri --admin
```

Chưa có lệnh khóa tài khoản hay đặt lại mật khẩu. Hiện phải sửa trực tiếp bảng `users` trong CSDL.

### Khóa API

Cho script gọi API không cần cookie. Mã đầy đủ chỉ hiện một lần lúc tạo.

```bash
uv run cds key create nguyenvana --name "may-tinh-co-quan" --days 90
```

```bash
uv run cds key list nguyenvana
```

```bash
uv run cds key revoke <id-khóa>
```

Người dùng cũng tạo khóa trên web, mục **Hồ sơ**. Dùng khóa với client dòng lệnh:

```bash
export CDS_URL=http://127.0.0.1:8765
export CDS_API_KEY=cds_xxxxxxxx
python client/cds_client.py submit truoc.tif sau.tif --wait
python client/cds_client.py download <mã-việc>
```

Khóa không có trong tham số dòng lệnh (`--key`) khi có thể, vì giá trị nằm trong lịch sử shell. Đặt `CDS_API_KEY`.

### Xóa việc và dọn đĩa

Trên web, mục **Việc**, nút **Xóa việc** xóa việc và toàn bộ thư mục `data/jobs/<id>` của việc đó. Quản trị xóa được việc của người khác. Việc đang chạy không xóa được. Client: `python client/cds_client.py delete <mã-việc> --yes`.

Chưa có xóa hàng loạt, hạn mức theo người dùng hay tự xóa kết quả cũ. Xem mục 7.

### Thư mục dữ liệu

```text
data/
  jobs/<id>/
    in/     ảnh tải lên (before, after; hoặc 1, 2, 3... với flycam)
    out/    kết quả: lop_bien_dong.tif, bien_dong.shp, báo cáo, bản đồ, ket_qua.zip
```

**Ảnh tải lên không bị xóa sau khi tính.** Mã hiện giữ `in/` cùng với `out/` cho đến khi xóa việc. Đây là điểm lệch với release note 1.0.0 và với thiết kế. Hai ảnh UAV lớn có thể chiếm hàng GB mỗi việc, nên đĩa đầy nhanh khi nhiều người dùng.

## 5. Sao lưu và phục hồi

Cần sao lưu cả DB và `data/jobs/`.

```bash
docker compose exec -T db pg_dump -U cds -Fc cds > cds.dump
```

Phục hồi. **Lệnh này ghi đè dữ liệu hiện tại.** Dừng hệ thống trước khi chạy.

```bash
docker compose exec -T db pg_restore -U cds -d cds --clean --if-exists < cds.dump
```

## 6. Nâng cấp và quay lại

Nâng cấp:

1. Sao lưu DB và `data/jobs/`.
2. Dừng `cds serve`.
3. `git pull`, rồi `uv sync`.
4. `uv run cds init-db` (tạo bảng mới nếu có, chạy lại được).
5. Khởi động lại, kiểm tra `/api/health`.

Quay lại phiên bản trước:

1. Dừng hệ thống.
2. Phục hồi bản sao lưu.
3. Chuyển code về tag cũ, chạy `uv sync`.
4. Khởi động lại.

Job đang chạy khi máy chủ dừng sẽ về `queued` khi worker khởi động lại, và được tính lại từ đầu.

Trên VPS Windows, quy trình khác (tác vụ `CDSWeb`, tệp zip): xem [Triển khai VPS](trien-khai-vps.md).

## 7. Xử lý sự cố

| Triệu chứng | Kiểm tra | Xử lý |
|---|---|---|
| `/api/health` báo lỗi `database` | `docker compose ps`, hoặc dịch vụ PostgreSQL | Khởi động DB, kiểm tra `CDS_DATABASE_URL` |
| Job đứng ở `queued` | Tiến trình worker còn chạy không | Chạy `cds serve` với `--role all` hoặc `--role worker`. Hiện chỉ có một worker, mỗi lần một việc |
| Job `failed`, "Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu." | RAM trống, kích thước ảnh | Đây là thông báo chung cho mọi lỗi ngoài dự kiến, gồm tiến trình tính bị kill vì hết RAM. Worker chưa ghi nguyên nhân ra log. Giảm kích thước ảnh, hoặc hạ `so_o_toi_da` trong `cds/algorithm/thuat_toan.py`, hoặc thêm RAM |
| Job `failed` có thông báo cụ thể | Đọc thông báo | Lỗi dữ liệu: ảnh không có toạ độ hoặc hệ toạ độ, ít hơn 3 kênh, hai ảnh không chồng lên nhau, độ phân giải quá khác nhau |
| Flycam: ảnh bị từ chối | Số điểm ảnh | Ảnh trên 100 triệu điểm ảnh bị từ chối. Ảnh nhỏ hơn được thu nhỏ còn 3000 điểm ở cạnh dài khi xử lý |
| Job `running` mãi | Worker có còn sống không | Khởi động lại máy chủ, job về `queued`. Chưa có giới hạn thời gian cho mỗi job |
| Đầy đĩa | `data/jobs/` | Xóa việc cũ trên web hoặc bằng client. Ảnh tải lên không tự xóa (mục 4). Hệ thống không tự xóa kết quả |
| Người dùng quên mật khẩu | | Chưa có lệnh. Tạo tài khoản mới hoặc sửa bảng `users` |
| Web hiện bản cũ sau khi sửa `web/` | | Nạp lại bằng Ctrl+F5 |

Nhật ký máy chủ là đầu ra của tiến trình `cds serve` (trên VPS: `C:\cds\data\server.log`). Chưa có nhật ký riêng cho từng job.

Phần xử lý sự cố của Sentinel-2, liên kết TBU, bộ quét thư mục `inbox` và đồng bộ địa giới thuộc thiết kế, chưa có trong mã.

## 7a. Câu hỏi thường gặp

**Hệ thống có cần EPSG nào không?** Không. Ảnh UAV phải là GeoTIFF có toạ độ và hệ toạ độ, 3 kênh R, G, B. Hệ nào cũng nhận (VN-2000, UTM, WGS84). Ảnh hệ độ tự đổi sang UTM, hai ảnh khác hệ tự nắn về một lưới. Ảnh flycam không cần toạ độ.

**Ảnh hai thời kỳ khác kích thước thì sao?** Thuật toán đặt cả hai lên một lưới chung theo vùng chồng lên nhau. Báo lỗi khi hai ảnh không chồng lên nhau hoặc độ phân giải quá khác nhau. Chưa thử trên cặp ảnh thật khác kích thước.

**Xóa dữ liệu thế nào?** Xem mục 4, "Xóa việc và dọn đĩa".

## 8. Bàn giao cho TBU

Phần này là thiết kế. `CDS_COOKIE_SECURE`, `CDS_ALLOWED_ORIGIN` và `CDS_PORT` chưa có trong mã, và kế hoạch tách dự án công khai bỏ phần TBU (xem [kế hoạch public](public-release-plan.md)).

1. Pull code từ repo, dùng tag phát hành.
2. Tạo subdomain riêng, cấu hình proxy HTTPS trỏ tới `CDS_PORT`.
3. Đặt `CDS_COOKIE_SECURE=true` và `CDS_ALLOWED_ORIGIN=https://<subdomain>`.
4. Cấu hình proxy cho phép thân yêu cầu tới 4 GB và tắt buffer khi tải lên.
5. Dùng PostGIS của Docker Compose, hoặc một server có sẵn có đủ extension trong [ERD](erd.md).
6. Tạo tài khoản quản trị bằng CLI.
7. Dùng Google Cloud project của TBU cho Earth Engine.
8. Kiểm tra `/api/health`, chạy một job UAV mẫu.

## 9. Kiểm tra bảo mật định kỳ

- Không có `.env` hoặc khóa Service Account trong repo.
- Cổng API không mở ra ngoài khi chưa có HTTPS.
- Đã xóa tài khoản của người không còn dùng.
- Log không chứa mật khẩu, token, giá trị cookie.
