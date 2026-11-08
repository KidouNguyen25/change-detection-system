# ADR-0001: Modular monolith, chạy theo vai trò

- **Trạng thái:** Đề xuất
- **Ngày:** 2026-11-09

## Bối cảnh

Hệ thống có ít người dùng, job dài và tốn RAM. Hạn bản đầu là 2026-11-12. Bản mẫu có một lớp `QuanLyViec` làm cả quét thư mục, hàng đợi, chạy job và truy vấn.

## Quyết định

Dùng một codebase, chia module `api`, `viec`, `tai_khoan`, `tinh_toan`, `tich_hop`. Chọn tiến trình bằng `cds serve --role all|api|worker`.

## Hệ quả

- Triển khai đơn giản, một máy chạy được toàn bộ.
- Tách máy tính toán chỉ cần đổi vai trò, nhưng phải dùng chung DB và thư mục dữ liệu.
- Ranh giới module dựa vào quy ước và review.

## Phương án đã loại

- **Microservices:** chi phí vận hành lớn so với số người dùng.
- **Giữ nguyên lớp `QuanLyViec`:** khó thêm flycam, Sentinel-2 và phân quyền.
