# Kiểm kê hiện trạng và kế hoạch dọn repo

Ngày: 2026-11-14. Phiên bản nền: 1.0.0. Đây là tài liệu làm việc nội bộ của đợt bàn giao; các bản chi tiết dưới đây là phụ lục và sẽ gỡ khỏi gói bàn giao cuối cùng.

| Mục | Nội dung | Phụ lục |
|---|---|---|
| Mã nguồn và cấu trúc đích | Tệp thừa, mã chết, tests, phụ thuộc, cấu trúc repo đích | [kiem-ke-atlas.md](kiem-ke-atlas.md) |
| Dựng và CI | CI, Docker, scripts, tools; thử clone sạch có chạy test | [kiem-ke-pulse.md](kiem-ke-pulse.md) |
| Dựng thử Docker | `docker compose up` trên bản clone sạch, chỗ người mới vướng | [kiem-ke-dung-thu.md](kiem-ke-dung-thu.md) |
| Tài liệu | Từng tài liệu: đúng hay sai bản 1.0.0, giữ, sửa, gộp, bỏ | [kiem-ke-yue.md](kiem-ke-yue.md) |
| Bí mật | Quét cây mã nguồn và lịch sử git | [kiem-ke-aegis.md](kiem-ke-aegis.md) |

## Kết luận chính

1. **Bí mật:** cây mã nguồn và lịch sử git sạch (không khóa, mật khẩu, JSON khóa Earth Engine). Tệp `.env` cục bộ có thông tin thật nhưng đã bị `.gitignore` loại. Cần xóa `.env` cục bộ và đổi mật khẩu máy chủ trước khi trao.
2. **Dựng:** `docker compose up -d --build` từ clone sạch chạy được (30 giây khi có bộ nhớ đệm), `/api/health` ok. `uv sync` 54 gói, 200 test qua.
3. **Người mới vướng:** thiếu `.env.example`; `CDS_SECRETS_KEY` đổi mỗi lần dựng lại làm khóa Earth Engine không đọc được; `cds create-user` hỏi mật khẩu tương tác; `init-db` mặc định nối `localhost:5432`; cổng 5432 và 8765 đặt cứng; README chưa có đường chạy trọn gói và dữ liệu mẫu.
4. **Cần gỡ:** `ndvi_change/`, `tests/`, `installer/`, `docker/run_release_test.sh`, `scripts/package.py`, `PLAN.md`, `docs/public-release-plan.md`, `docs/huong-dan-dang-nhap-gee.md` (thay bằng hướng dẫn nạp khóa trên web).
5. **Tài liệu lỗi thời:** SRS, SAD, runbook, test-plan, ci, trạng thái dự án, triển khai VPS vẫn ghi Sentinel-2, danh mục tỉnh huyện, HTTPS và lưu việc 30 ngày là chưa có hoặc ngoài phạm vi. Mọi chỗ nhắc đơn vị nhận cũ phải gỡ.
6. **Đính chính quyết định:** Sentinel-2 đã được triển khai đầy đủ; tài liệu phải mô tả đúng, không để trống.
7. **Chính sách lưu việc đã đổi:** chưa lưu thì hết hạn sau 7 ngày kể từ lúc xong; "Lưu" giữ 30 ngày; "Xóa" ẩn ngay và xóa hẳn sau 7 ngày. Tài liệu phải theo quy tắc này.

## Việc của giai đoạn 2

- Gỡ các tệp ở mục 4; chuyển `client/test_cds_client.py` vào `tests_cds/`; nâng phiên bản `pyproject.toml` lên 1.0.0.
- `.env.example` đầy đủ chú thích; tự sinh `CDS_SECRETS_KEY` cố định lần đầu (tệp khóa trong volume).
- Lệnh tạo tài khoản không tương tác (mật khẩu qua biến môi trường hoặc `--password-stdin`); `init-db` báo rõ đích kết nối.
- Cổng cấu hình qua biến môi trường; README có đường chạy trọn gói bằng Docker.
- Bộ dữ liệu mẫu tự sinh (dưới 5 MB) để chạy thử UAV và Flycam không cần khóa Earth Engine.
- `NOTICE` bản quyền nhóm tác giả; `docs/du-lieu-va-ban-quyen.md` liệt kê dữ liệu của thầy đi kèm, ảnh nền (tác giả, giấy phép CC BY-SA 3.0, nguồn), dữ liệu hành chính.
- Cấu trúc đích: xem mục 7 trong [kiem-ke-atlas.md](kiem-ke-atlas.md); tên tài liệu đích: `cai-dat`, `nguoi-dung`, `quan-tri`, `phat-trien`, `van-hanh`, `thuat-toan`, `bao-mat`, `du-lieu-va-ban-quyen`.

## Trước khi đóng gói bàn giao

Gỡ các phụ lục `kiem-ke-*.md` (chứa tên nội bộ) hoặc viết lại thành báo cáo sạch; chạy lại quét bí mật trên bản cuối.
