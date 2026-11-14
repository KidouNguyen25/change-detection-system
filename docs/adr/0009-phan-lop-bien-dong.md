# ADR-0009: Bốn lớp biến động, không tính sinh trưởng

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Bản mẫu có 5 lớp, gồm các mức tăng trưởng và suy giảm. Nhóm kỹ thuật đề tài cho rằng đánh giá sinh trưởng còn cần chiều cao, đường kính; ảnh chỉ phù hợp xác định độ tàn che và diện tích liền vùng. Người hướng dẫn chốt không tính sinh trưởng tốt/xấu.

## Quyết định

| Mã | Lớp | `THAY_DOI` |
|---|---|---|
| 0 | Không thay đổi | 0 |
| 1 | Tăng cây | 1 |
| 2 | Mất cây | 1 |
| 3 | Thay đổi trên tán cũ | 1 |

Mất cây chỉ tính khi không còn tán xanh, mất kết cấu hoặc tối đi. Lớp 3 tắt được bằng `CDS_CLASS3_ENABLED`. Khi tắt, vùng lớp 3 trở thành lớp 0.

## Hệ quả

- Bảng lớp, chú giải, báo cáo, web và kiểm thử phải đổi.
- Số liệu sai số cũ tính theo 5 lớp, phải chạy lại.
- Sai số lớn nhất hiện nằm ở lớp tăng cây và mất cây, nên gộp lớp không tự làm giảm sai số.

## Phương án đã loại

- **Chỉ có 3 lớp, bỏ thay đổi trên tán cũ:** mất một loại thay đổi có thật. Người dùng chọn giữ lại, bỏ sau nếu người hướng dẫn không cần.
- **Giữ 5 lớp:** trái với kết luận của người hướng dẫn.
