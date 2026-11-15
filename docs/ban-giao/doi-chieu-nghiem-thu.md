# Đối chiếu tiêu chí nghiệm thu

Phiên bản 1.0.0. Mỗi tiêu chí kèm bằng chứng đã kiểm. Chi tiết lệnh và kết quả: [nhat-ky-kiem-nghiem.md](nhat-ky-kiem-nghiem.md).

| STT | Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|---|
| 1 | Clone sạch, `cp .env.example .env`, `docker compose up`: `/api/health` ok, tạo tài khoản bằng một lệnh, đăng nhập, chạy việc thử bằng dữ liệu mẫu | Đạt | Dựng 40 giây, health `ok` bản 1.0.0, tài khoản đầu tự tạo từ biến môi trường, việc mẫu UAV và Flycam đều `done`. Ảnh chụp giao diện thật nằm ở `docs/images/` |
| 2 | `pytest` với cơ sở dữ liệu thật, `ruff check`, `ruff format --check`, CI xanh | Đạt | 216 test qua, `ruff` sạch, CI GitHub 6 job xanh |
| 3 | Không còn plugin cũ, `PLAN.md`, tệp tạm; không khóa, mật khẩu, địa chỉ máy chủ riêng, email trong cây mã; có `NOTICE` | Đạt, có lưu ý | Đã xóa `ndvi_change/`, `tests/`, `installer/`, `PLAN.md`. Quét tự động cây mã không còn email, IP, tên tài khoản. Quét `gitleaks` lịch sử: 5 cảnh báo đều là chuỗi mẫu trong tài liệu và test. Lưu ý: hai đường dẫn asset Earth Engine của nhóm nghiên cứu nằm trong `cds/sentinel2/pipeline.py` (không phải bí mật, xem [huong-dan-chuyen-giao.md](huong-dan-chuyen-giao.md)) |
| 4 | Tài liệu trong `docs/` khớp bản 1.0.0, lệnh đã chạy thử, có mục lục | Đạt phần lớn | Tên tệp kết quả và biến môi trường trong tài liệu đã đối chiếu tự động với mã; liên kết nội bộ không hỏng; mục lục `docs/README.md`. Chưa kiểm chứng: dựng trên Linux, các lệnh Windows trong `trien-khai-vps.md` |
| 5 | Có danh mục sản phẩm, dữ liệu và mô hình đi kèm, hướng dẫn chuyển giao tài khoản và khóa, rủi ro, việc tiếp theo | Đạt | [danh-muc-san-pham.md](danh-muc-san-pham.md), [../du-lieu-va-ban-quyen.md](../du-lieu-va-ban-quyen.md), [huong-dan-chuyen-giao.md](huong-dan-chuyen-giao.md), [rui-ro-va-han-che.md](rui-ro-va-han-che.md), [viec-can-lam-tiep.md](viec-can-lam-tiep.md) |
| 6 | Tag `v1.0.0`, gói zip từ `git archive` kèm sha256, đã đẩy lên kho từ xa | Đạt | Tag `v1.0.0` và bản phát hành chứa tệp zip và tệp `.sha256` trên kho từ xa |

## Tồn đọng đã biết

- Dựng Docker từ đầu trên Linux và dựng lần đầu không có bộ nhớ đệm chưa kiểm chứng.
- Tiêu chuẩn triều và kết quả phân loại chưa kiểm chứng ngoài thực địa (xem [rui-ro-va-han-che.md](rui-ro-va-han-che.md)).
