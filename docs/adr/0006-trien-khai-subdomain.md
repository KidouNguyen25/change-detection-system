# ADR-0006: Máy riêng trước, subdomain TBU sau

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Bản đầu cần chạy thử sớm, chưa phụ thuộc hạ tầng TBU. Nếu ổn, TBU sẽ tự pull code về triển khai.

## Quyết định

Giai đoạn 1 chạy trên máy riêng. Giai đoạn 2 do TBU triển khai trên subdomain riêng, sau proxy HTTPS. Mọi cấu hình đọc từ biến môi trường.

## Hệ quả

- Không bị ràng buộc bởi CSP của host chính.
- Không dùng chung cookie với TBU; xem [ADR-0005](0005-tai-khoan-rieng-lien-ket-tbu.md).
- Không gọi API TBU từ trình duyệt, vì TBU từ chối origin lạ. Mọi lời gọi đi từ server.
- Hướng dẫn cho TBU nằm trong [Runbook](../runbook.md).

## Phương án đã loại

- **Đường dẫn con trên host chính:** cần TBU sửa nginx và chịu chung CSP; một lỗi XSS sẽ ảnh hưởng hệ thống lớn.
