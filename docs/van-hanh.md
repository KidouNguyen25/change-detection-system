# Hướng dẫn vận hành hệ thống Change Detection System (CDS)

Tài liệu hướng dẫn quản trị viên và đội ngũ vận hành hệ thống phát hiện biến động bề mặt đất (CDS) phiên bản **1.0.0**.

---

## 1. Giám sát hoạt động hệ thống

### 1.1. Kiểm tra trạng thái dịch vụ (Container)

Đối với hệ thống triển khai qua Docker Compose:

```bash
docker compose ps
```

Xem log theo thời gian thực của ứng dụng và cơ sở dữ liệu:

```bash
# Xem log ứng dụng web & worker
docker compose logs -f app

# Xem log cơ sở dữ liệu PostGIS
docker compose logs -f db
```

### 1.2. Kiểm tra sức khỏe qua API (/api/health)

Gửi yêu cầu định kỳ đến endpoint giám sát:

```bash
curl -s http://localhost:8765/api/health
```

Cấu trúc phản hồi chuẩn:

```json
{
  "status": "ok",
  "version": "1.0.0",
  "time": "2026-11-14T17:59:22Z",
  "database": "ok",
  "queue": {
    "queued": 0,
    "running": 0
  },
  "last_scan_at": null,
  "storage": {
    "free_gb": 911.4,
    "low": false
  }
}
```

Các chỉ số quan trọng cần theo dõi:
- **`database`**: Phải trả về `"ok"`. Nếu báo `"error"`, CSDL PostgreSQL bị ngắt kết nối hoặc lỗi cấu trúc.
- **`queue.queued`** và **`queue.running`**: Số lượng tác vụ đang chờ xử lý và đang chạy. Nếu số `queued` tăng cao liên tục mà `running` bằng 0, tiến trình Worker có thể đã bị dừng.
- **`storage.free_gb`** và **`storage.low`**: Dung lượng đĩa trống tại thư mục dữ liệu `data/`. Khi dung lượng dưới 3.0 GB, `storage.low` sẽ chuyển thành `true` và hệ thống tự động từ chối tiếp nhận yêu cầu phân tích mới với mã lỗi HTTP 507.

---

## 2. Sao lưu và khôi phục dữ liệu (Backup & Recovery)

Hệ thống lưu trữ hai nhóm dữ liệu:
1. **Cơ sở dữ liệu PostgreSQL/PostGIS**: Chứa thông tin người dùng, khóa API, danh mục việc, tham số và đa giác biến động không gian.
2. **Thư mục dữ liệu (`data/jobs/`)**: Chứa ảnh gốc tải lên (`in/`) và toàn bộ tệp kết quả phân tích (`out/`).

### 2.1. Sao lưu cơ sở dữ liệu

Sử dụng định dạng nén tùy biến (`-Fc`) của PostgreSQL:

- **Trên môi trường Linux / macOS:**
  ```bash
  docker compose exec -T db pg_dump -U cds -Fc cds > cds_backup_$(date +%Y%m%d_%H%M%S).dump
  ```
- **Trên môi trường Windows (PowerShell):**
  > [!IMPORTANT]
  > Trên Windows PowerShell, toán tử chuyển hướng luồng `>` mặc định chuyển đổi dữ liệu thành văn bản UTF-16LE, gây hỏng tệp sao lưu nhị phân của `pg_dump`. Quản trị viên cần chạy qua trình thông dịch `cmd /c`:
  ```powershell
  cmd /c "docker compose exec -T db pg_dump -U cds -Fc cds > cds_backup.dump"
  ```

### 2.2. Khôi phục cơ sở dữ liệu

> [!CAUTION]
> Quá trình khôi phục sẽ làm sạch và ghi đè toàn bộ dữ liệu hiện có. Hãy dừng nhận việc mới trước khi thực hiện.

- **Trên môi trường Linux / macOS:**
  ```bash
  docker compose exec -T db pg_restore -U cds -d cds --clean --if-exists < cds_backup.dump
  ```
- **Trên môi trường Windows:**
  ```powershell
  cmd /c "docker compose exec -T db pg_restore -U cds -d cds --clean --if-exists < cds_backup.dump"
  ```

### 2.3. Sao lưu thư mục tệp kết quả (`data/jobs/`)

Sao lưu toàn bộ thư mục dữ liệu bằng công cụ lưu trữ chuẩn:

```bash
# Nén thư mục dữ liệu thành tệp tar.gz
tar -czvf cds_jobs_data_$(date +%Y%m%d).tar.gz data/jobs/
```

Khôi phục thư mục dữ liệu:

```bash
tar -xzvf cds_jobs_data_20261114.tar.gz -C ./
```

---

## 3. Quản trị dung lượng đĩa và chính sách lưu trữ (Retention Policy)

### 3.1. Cơ chế cảnh báo và an toàn ổ đĩa

Hệ thống tích hợp bộ giám sát dung lượng đĩa tự động tại `cds/storage.py`:
- Khi ổ đĩa máy chủ còn **dưới 3.0 GB dung lượng trống**, cờ `storage.low` kích hoạt.
- Mọi yêu cầu tạo việc mới (`POST /api/jobs`) hoặc tải ảnh lên (`PUT /api/jobs/{id}/images/{role}`) sẽ bị từ chối ngay lập tức với mã phản hồi **HTTP 507 Insufficient Storage** nhằm bảo vệ CSDL khỏi tình trạng hỏng dữ liệu khi cạn kiệt bộ nhớ.

### 3.2. Chính sách vòng đời và dọn dẹp dữ liệu (Retention Policy)

Chính sách dọn dẹp được định nghĩa chặt chẽ trong `cds/db.py`:

| Trạng thái việc | Điều kiện áp dụng | Chính sách lưu trữ |
|---|---|---|
| **Việc tạm (Chưa lưu)** | `saved_at IS NULL` | Tự động dọn dẹp và xóa tệp kết quả sau **7 ngày** kể từ thời điểm hoàn thành (`finished_at`). |
| **Việc đã lưu** | `saved_at IS NOT NULL` | Được duy trì lưu trữ an toàn trong vòng **30 ngày** kể từ ngày người dùng bấm lưu (`saved_at`). |
| **Xóa mềm (Thùng rác)** | `archived_at IS NOT NULL` | Ẩn ngay lập tức khỏi danh sách việc trên giao diện; bị xóa vĩnh viễn khỏi CSDL và ổ đĩa sau **7 ngày** kể từ `archived_at`. |

---

## 4. Quản trị tài khoản và khóa API qua giao diện dòng lệnh (CLI)

Quản trị viên có toàn quyền cấp phát và quản lý thông qua lệnh `cds`:

### 4.1. Tạo tài khoản người dùng

```bash
# Tạo tài khoản người dùng thông thường
uv run cds create-user nguyenvanb --name "Nguyễn Văn B"

# Tạo tài khoản có quyền Quản trị viên hệ thống
uv run cds create-user admin --admin --name "Quản trị viên"
```
Hệ thống sẽ hiển thị dấu nhắc nhập mật khẩu an toàn (mật khẩu được băm bằng thuật toán Argon2id).

Nếu thực hiện trong môi trường tự động hóa hoặc Docker, truyền mật khẩu qua biến môi trường với tham số `--password-env`:

```bash
export USER_PW="MatKhauAnToan999!"
uv run cds create-user bot_worker --password-env USER_PW
```

### 4.2. Quản lý khóa API (API Keys)

Khóa API dùng để xác thực cho các kịch bản tự động, máy trạm bên ngoài hoặc client dòng lệnh mà không cần đăng nhập qua cookie Web:

```bash
# Tạo khóa API cho một người dùng (hạn dùng mặc định 90 ngày)
uv run cds key create nguyenvanb --name "may-tram-gis-01" --days 90

# Liệt kê danh sách khóa đã cấp phát
uv run cds key list nguyenvanb

# Thu hồi (hủy hiệu lực) một khóa API
uv run cds key revoke <id_khoa>
```

---

## 5. Xử lý sự cố thường gặp (Troubleshooting)

| Sự cố | Nguyên nhân có thể | Hướng xử lý |
|---|---|---|
| **API `/api/health` trả về `database: error`** | Container CSDL chưa khởi động xong hoặc sai chuỗi kết nối `CDS_DATABASE_URL`. | Kiểm tra `docker compose ps` xem container `db` có chạy và `healthy` không. Kiểm tra cổng và thông tin xác thực CSDL trong `.env`. |
| **Việc phân tích đứng yên ở trạng thái `queued`** | Tiến trình Worker chưa được khởi chạy hoặc bị chết đột ngột. | Đảm bảo `cds serve` chạy với cờ `--role all` (hoặc `--role worker`). Nếu chạy container, kiểm tra log qua `docker compose logs app`. Khởi động lại container ứng dụng để trả các việc dang dở về hàng đợi. |
| **Việc báo lỗi `failed` khi chạy ảnh UAV lớn** | Vượt quá số ô tính toán hoặc thiếu bộ nhớ RAM máy chủ. | Tăng dung lượng RAM máy chủ hoặc giảm tham số `CDS_SO_O_TOI_DA` trong `.env` (mặc định 16 triệu ô, giảm xuống 8 triệu ô nếu máy ít RAM). |
| **Lỗi tải ảnh báo HTTP 507** | Ổ đĩa máy chủ còn dưới 3 GB trống. | Xóa bớt các việc cũ không cần thiết hoặc mở rộng dung lượng ổ đĩa máy chủ. |
| **Log container báo: `[entrypoint] tạo tài khoản thất bại`** | Tài khoản quản trị đã tồn tại từ trước trong CSDL khi container khởi động lại. | Đây là thông báo ghi nhận thông thường của script khởi tạo, không phải sự cố. Hệ thống vẫn duy trì tài khoản cũ an toàn. |

---

## 6. Quy trình nâng cấp và quay lui (Upgrade & Rollback)

### 6.1. Quy trình nâng cấp phiên bản

1. **Sao lưu an toàn:** Thực hiện sao lưu CSDL và thư mục `data/jobs/` theo mục 2.
2. **Kéo mã nguồn mới:**
   ```bash
   git pull origin main
   ```
3. **Cập nhật và build lại container:**
   ```bash
   docker compose up -d --build
   ```
4. **Kiểm tra sau nâng cấp:**
   ```bash
   curl http://localhost:8765/api/health
   ```
   Kiểm tra giao diện Web và thực hiện thử nghiệm một phân tích mẫu.

### 6.2. Quy trình quay lui khi gặp sự cố

1. **Dừng hệ thống:**
   ```bash
   docker compose down
   ```
2. **Chuyển mã nguồn về thẻ phiên bản (tag) ổn định trước đó:**
   ```bash
   git checkout v1.0.0
   ```
3. **Khôi phục CSDL từ bản sao lưu:**
   Thực hiện theo hướng dẫn mục 2.2.
4. **Khởi động lại hệ thống:**
   ```bash
   docker compose up -d --build
   ```
