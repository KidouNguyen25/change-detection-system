# Security Document - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1, bản nháp |
| Ngày | 2026-11-09 |
| Trạng thái | Thiết kế. Các biện pháp dưới đây chưa được hiện thực |
| Liên quan | [SRS](srs.md), [SAD](sad.md), [Runbook](runbook.md), [Test Cases](test-cases.md), [ADR-0005](adr/0005-tai-khoan-rieng-lien-ket-tbu.md) |

## 1. Phạm vi

Tài liệu này mô tả tài sản cần bảo vệ, mối đe dọa, biện pháp kiểm soát và cách xử lý sự cố của bản 1.0.0.

Ngoài phạm vi: bảo mật hạ tầng và mã nguồn của hệ thống lớn TBU, bảo mật của Google Cloud.

## 2. Tài sản và phân loại dữ liệu

| Dữ liệu | Mức | Nơi lưu | Nguyên tắc |
|---|---|---|---|
| Mật khẩu và token TBU | Tối mật | Chỉ trong bộ nhớ, trong một yêu cầu | Không ghi xuống đĩa, DB, log |
| Khóa Service Account Earth Engine | Tối mật | Tệp trên máy chủ, ngoài repo | Chỉ tiến trình cần dùng mới đọc |
| Mật khẩu DB, chuỗi kết nối | Tối mật | Biến môi trường, `.env` | Không commit |
| Mật khẩu tài khoản riêng | Tối mật | DB, dạng băm Argon2 | Không khôi phục được, chỉ đặt lại |
| Giá trị cookie phiên | Tối mật | Trình duyệt; DB lưu SHA-256 | Không ghi log |
| Tên đăng nhập, tên hiển thị, đơn vị, id TBU | Cá nhân | DB | Chỉ lưu thứ cần dùng |
| Ảnh UAV, flycam, polygon, kết quả | Nội bộ | Thư mục dữ liệu, DB | Chỉ người đã đăng nhập mới xem |
| Tỉnh, huyện, khu vực | Công khai | DB | Không có yêu cầu riêng |

Hệ thống không lưu `phone`, `address`, `email` của TBU.

Hệ thống xử lý dữ liệu cá nhân ở mức tên đăng nhập, người thực hiện và đơn vị. Khi triển khai, TBU cần đối chiếu với quy định về bảo vệ dữ liệu cá nhân hiện hành.

## 3. Ranh giới tin cậy

| Ranh giới | Bên ngoài | Bên trong | Kiểm soát |
|---|---|---|---|
| B1 | Trình duyệt, client API | API | Phiên, kiểm tra đầu vào, `Origin`, HTTPS |
| B2 | Thư mục quét | Bộ quét | Chỉ người có quyền trên máy chủ mới chép được |
| B3 | Tệp do người dùng tải lên | Tiến trình con | Danh sách định dạng, giới hạn kích thước, cô lập tiến trình |
| B4 | API, worker | PostgreSQL | Không mở cổng DB ra ngoài |
| B5 | Backend | TBU | HTTPS, timeout; coi dữ liệu trả về là không tin cậy |
| B6 | Worker | Earth Engine | HTTPS, Service Account |

## 4. Mô hình mối đe dọa (STRIDE)

| Mã | Loại | Mối đe dọa | Mức | Biện pháp |
|---|---|---|---|---|
| T-01 | Giả mạo | Dò mật khẩu tài khoản riêng | Cao | SEC-02, SEC-13 |
| T-02 | Giả mạo | Dùng endpoint TBU của hệ thống để dò mật khẩu TBU | Cao | SEC-13 |
| T-03 | Giả mạo | Đánh cắp cookie phiên | Cao | SEC-07, SEC-17, SEC-20 |
| T-04 | Giả mạo | CSRF trên thao tác xóa, liên kết | Trung bình | SEC-07, SEC-08 |
| T-05 | Giả mạo | Gắn tài khoản TBU của người khác vào tài khoản mình | Trung bình | SEC-05, bắt buộc xác thực TBU khi liên kết |
| T-06 | Sửa đổi | Tên tệp chứa `../` ghi đè tệp ngoài thư mục job | Cao | SEC-10 |
| T-07 | Sửa đổi | Tiêm SQL qua tham số lọc | Cao | SEC-22 |
| T-08 | Sửa đổi | Tệp zip SHP giải nén ra ngoài thư mục tạm | Cao | SEC-15 |
| T-09 | Sửa đổi | Tên job hoặc ghi chú chứa script, chạy trong web hoặc báo cáo HTML | Cao | SEC-17 |
| T-10 | Chối bỏ | Không biết ai đã xóa job | Trung bình | SEC-21 |
| T-11 | Lộ thông tin | Mật khẩu TBU bị nghe lén khi form chạy qua HTTP | Cao | SEC-05 |
| T-12 | Lộ thông tin | Mật khẩu, token, khóa nằm trong log hoặc repo | Cao | SEC-03, SEC-04, SEC-06 |
| T-13 | Lộ thông tin | Truy cập tệp kết quả không cần đăng nhập | Cao | SEC-01 |
| T-14 | Lộ thông tin | Tệp `.vrt` đọc tệp cục bộ hoặc gọi URL ngoài | Cao | SEC-16 |
| T-15 | Lộ thông tin | Đọc ảnh ngoài thư viện qua `before_image` | Cao | SEC-12 |
| T-16 | Lộ thông tin | Lộ `owner`, `address` từ dữ liệu TBU | Trung bình | Bản đầu không lấy `spatial-layers` |
| T-17 | Từ chối dịch vụ | Tải tệp rất lớn làm đầy đĩa | Cao | SEC-11, SEC-19 |
| T-18 | Từ chối dịch vụ | Ảnh hoặc zip nhỏ nhưng giải nén rất lớn | Cao | SEC-14, SEC-15 |
| T-19 | Từ chối dịch vụ | Tạo nhiều job làm nghẽn hàng đợi | Trung bình | Chỉ tài khoản do quản trị cấp mới tạo được job |
| T-20 | Từ chối dịch vụ | Dùng hết hạn mức Earth Engine | Trung bình | Giới hạn vùng, cảnh báo 50 tile |
| T-21 | Leo thang | Người dùng xóa job của người khác | Cao | SEC-09 |
| T-22 | Leo thang | Tệp ảnh độc khai thác lỗ hổng thư viện đọc ảnh | Trung bình | SEC-14, SEC-16, SEC-19, SEC-23 |
| T-23 | Lộ thông tin | Khóa EE lộ qua lỗi API hoặc log | Cao | SEC-24 |
| T-24 | Sửa đổi | AOI độc hại (đỉnh >2000, tự giao, ngoài ranh) gây lỗi hoặc truy cập vùng cấm | Cao | SEC-25 |
| T-25 | Sửa đổi | Tải tệp không trong whitelist Sentinel-2 (path traversal) | Cao | SEC-26 |
| T-26 | Leo thang | Người dùng giải mã khóa EE của người dùng khác | Cao | SEC-27 |

## 5. Biện pháp kiểm soát

Các ca `TC-SEC` được định nghĩa ở mục 6. Các ca khác nằm trong [Test Cases](test-cases.md).

| Mã | Biện pháp | Yêu cầu | Ca kiểm thử |
|---|---|---|---|
| SEC-01 | Mọi `/api/*` cần phiên hợp lệ, trừ `/api/health` và route đăng nhập. Áp dụng cả cho tải tệp | NFR-9 | TC-AUTH-05 |
| SEC-02 | Mật khẩu băm bằng Argon2; tối thiểu 12 ký tự | NFR-10 | TC-AUTH-02, TC-SEC-01 |
| SEC-03 | Không ghi mật khẩu, token, cookie vào log; body của route đăng nhập không được log | NFR-10 | TC-AUTH-13, TC-SEC-02 |
| SEC-04 | Không lưu mật khẩu và token TBU | NFR-11 | TC-AUTH-13 |
| SEC-05 | Form TBU chỉ hoạt động qua localhost hoặc HTTPS | NFR-12 | TC-AUTH-16 |
| SEC-06 | Bí mật đọc từ biến môi trường hoặc tệp ngoài repo; CI quét bí mật | NFR-13 | TC-NFR-02, TC-S2-10 |
| SEC-07 | Cookie `HttpOnly`, `SameSite=Lax`, có `Secure` khi chạy HTTPS | NFR-14 | TC-AUTH-15 |
| SEC-08 | `POST`, `PUT`, `DELETE` kiểm tra `Origin` | REQ-AUTH-5 | TC-AUTH-18 |
| SEC-09 | Chỉ người tạo và quản trị được xóa; quy tắc nằm ở một module | REQ-DATA-6 | TC-DATA-06, TC-DATA-07 |
| SEC-10 | Chuẩn hóa tên tệp; đường dẫn cuối phải nằm trong thư mục job | REQ-JOB-1 | TC-JOB-16, TC-VIEW-06 |
| SEC-11 | Giới hạn 4 GB mỗi ảnh, kiểm tra trước khi ghi đĩa | REQ-JOB-7 | TC-JOB-14 |
| SEC-12 | Ảnh từ thư viện phải nằm trong `CDS_LIBRARY_DIRS` sau khi phân giải đường dẫn | REQ-JOB-1 | TC-JOB-05 |
| SEC-13 | Giới hạn đăng nhập sai: 5 lần trong 15 phút theo tài khoản và IP, áp dụng cả route TBU | NFR-19 | TC-SEC-03 |
| SEC-14 | Giới hạn số pixel của ảnh trước khi đọc; đọc ảnh trong tiến trình con có giới hạn thời gian | NFR-20 | TC-SEC-04 |
| SEC-15 | Tệp vùng tính tối đa 20 MB; zip giới hạn dung lượng giải nén và số tệp, chặn đường dẫn thoát thư mục | NFR-21 | TC-SEC-05 |
| SEC-16 | Chỉ nhận định dạng ảnh trong danh sách cho phép, **không nhận `.vrt` từ người dùng**, không nhận đường dẫn `/vsi` | NFR-22 | TC-SEC-06 |
| SEC-17 | Thoát HTML mọi nội dung người dùng trên web và báo cáo; đặt CSP, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` | NFR-23 | TC-SEC-07 |
| SEC-18 | PostGIS chỉ nghe trên `127.0.0.1` hoặc mạng nội bộ của Docker; mật khẩu DB không để mặc định | NFR-24 | TC-SEC-08 |
| SEC-19 | Chạy dịch vụ bằng tài khoản không phải admin; theo dõi dung lượng đĩa, từ chối tải lên khi gần đầy | NFR-25 | TC-SEC-09 |
| SEC-20 | Token phiên ngẫu nhiên 256 bit; tạo phiên mới khi đăng nhập; khóa tài khoản thì hủy mọi phiên; thời hạn mặc định 24 giờ | NFR-26 | TC-AUTH-04, TC-SEC-10 |
| SEC-21 | Ghi nhật ký đăng nhập, liên kết, xóa job: ai, khi nào, kết quả | NFR-27 | TC-SEC-11 |
| SEC-22 | Chỉ dùng truy vấn có tham số qua SQLAlchemy | NFR-28 | TC-SEC-12 |
| SEC-23 | CI chạy `pip-audit`, `gitleaks`; cập nhật thư viện đọc ảnh khi có lỗ hổng | NFR-13 | [CI](ci.md) job `security` |
| SEC-24 | Khóa EE mã hóa Fernet per-user (HKDF từ `CDS_SECRETS_KEY`); chỉ lưu ciphertext; GET chỉ trả `configured`, `fingerprint`, `project`; PUT bắt buộc HTTPS (trừ loopback); lỗi không phản chiếu khóa | NFR-20, NFR-21, NFR-22 | TC-S2-08, TC-S2-09, TC-S2-10, TC-SEC-02 |
| SEC-25 | Ngưỡng mây AOI giới hạn 0–100%; ngoài phạm vi trả 400 | NFR-23 | TC-S2-02, TC-S2-03, TC-S2-11 |
| SEC-26 | AOI Sentinel-2 kiểm tra GeoJSON hợp lệ, ranh giới Thai Thuy, đỉnh ≤2000, không tự giao; sai trả 400 | NFR-24 | TC-S2-12 |
| SEC-27 | Tải tệp kết quả Sentinel-2 chỉ cho phép whitelist tên tệp (`s2_*.png`, `.json`, `.csv`, `.geojson`, `.shp`, `.kml`, `.kmz`); khác trả 400 | NFR-25 | TC-S2-13, TC-S2-14 |
| SEC-28 | Ciphertext EE cô lập per-user (khóa riêng HKDF); user A không giải mã được ciphertext user B | NFR-26 | TC-S2-08 |

## 6. Ca kiểm thử bảo mật bổ sung

| Mã | Biện pháp | Mức | Bước | Kết quả mong đợi |
|---|---|---|---|---|
| TC-SEC-01 | SEC-02 | I | Tạo tài khoản với mật khẩu 8 ký tự | Bị từ chối |
| TC-SEC-02 | SEC-03 | I | Chạy luồng đăng nhập, liên kết; tìm chuỗi mật khẩu thử trong toàn bộ log | Không có |
| TC-SEC-03 | SEC-13 | I | Đăng nhập sai 6 lần, cả route thường và route TBU | Lần thứ 6 bị chặn; TBU không nhận thêm yêu cầu |
| TC-SEC-04 | SEC-14 | I | GeoTIFF khai báo kích thước cực lớn | Từ chối trước khi cấp phát bộ nhớ |
| TC-SEC-05 | SEC-15 | I | Zip có `../x`, zip giải nén vượt giới hạn | `400`, không có tệp ngoài thư mục tạm |
| TC-SEC-06 | SEC-16 | I | Tải `.vrt` trỏ tới tệp cục bộ; gửi đường dẫn `/vsicurl/` | `400`, không đọc tệp, không gọi mạng |
| TC-SEC-07 | SEC-17 | E | Đặt tên job và ghi chú là `<img src=x onerror=alert(1)>` | Hiện dạng chữ trên web và báo cáo, có đủ header |
| TC-SEC-08 | SEC-18 | M | Quét cổng từ máy khác | Cổng PostgreSQL không truy cập được |
| TC-SEC-09 | SEC-19 | I | Giả lập đĩa gần đầy, tải ảnh | Bị từ chối, không có tệp dở |
| TC-SEC-10 | SEC-20 | I | Đăng nhập lại; đọc DB | Phiên mới khác phiên cũ; DB chỉ có SHA-256 |
| TC-SEC-11 | SEC-21 | I | Đăng nhập, liên kết, xóa job | Có bản ghi nhật ký, không chứa bí mật |
| TC-SEC-12 | SEC-22 | I | Gửi `' OR 1=1 --` vào tham số lọc | Không có truy vấn ngoài ý muốn |
| TC-S2-02 | SEC-25 | U | Gọi `pair` với `cloud_threshold=-1` hoặc `101` | `400` |
| TC-S2-03 | SEC-25 | U | Gọi `pair` với `cloud_threshold=NaN` | `400` |
| TC-S2-11 | SEC-25 | U | Gọi `pair` với `cloud_threshold=150` | `400` |
| TC-S2-12 | SEC-26 | U | Gọi `pair` với AOI GeoJSON sai (Point, đỉnh >2000, tự giao, ngoài ranh) | `400` |
| TC-S2-13 | SEC-27 | I | Tải tệp không trong whitelist Sentinel-2 (`evil.exe`, `../etc/passwd`) | `400` |
| TC-S2-14 | SEC-27 | I | Tải tệp trong whitelist (`.png`, `.json`, `.csv`, `.geojson`, `.shp`, `.kml`, `.kmz`) | Không `400` (có thể `404` nếu chưa có file) |
| TC-S2-08 | SEC-28 | I | PUT EE key user A, GET user B credentials | User B `get_user_ee_credentials` trả `None` |
| TC-S2-09 | SEC-24 | I | GET `/api/profile/earth-engine` sau khi PUT | Chỉ `configured`, `fingerprint`, `project`; không có khóa |
| TC-S2-10 | SEC-24 | I | PUT EE key qua HTTP remote (không phải loopback) | `400` |

## 7. Quản lý bí mật

| Bí mật | Nơi lưu | Ai giữ | Đổi khi |
|---|---|---|---|
| Mật khẩu DB | `.env` trên máy chủ | Quản trị | Khi bị lộ, khi đổi người quản trị, khi bàn giao TBU |
| Khóa Service Account | Tệp ngoài repo, chỉ tài khoản dịch vụ đọc được | Chủ Google Cloud project | Khi bị lộ, khi bàn giao TBU |
| Mật khẩu quản trị | Người quản trị | Quản trị | Khi bị lộ, khi đổi người |

Quy tắc:

- Không gửi bí mật qua chat, email, form, hoặc tài liệu.
- Không truyền mật khẩu qua tham số dòng lệnh.
- Mỗi môi trường dùng bí mật riêng. Khi bàn giao, TBU tạo khóa mới.
- Khóa Service Account chỉ có quyền tối thiểu để dùng Earth Engine.

## 8. Yêu cầu theo giai đoạn triển khai

| Nội dung | Máy riêng | TBU, subdomain |
|---|---|---|
| Địa chỉ nghe | `127.0.0.1` | Sau proxy, không mở cổng ứng dụng ra ngoài |
| HTTPS | Không, chỉ localhost | Bắt buộc |
| `CDS_COOKIE_SECURE` | `false` | `true` |
| `CDS_ALLOWED_ORIGIN` | Không cần | `https://<subdomain>` |
| Form TBU | Chỉ từ localhost | Chỉ qua HTTPS |
| Khóa Earth Engine | Project của người phát triển | Project của TBU |

Không mở máy riêng ra mạng khi chưa có HTTPS.

## 9. Xử lý sự cố

Quy trình chung:

1. Phát hiện và ghi lại thời điểm, dấu hiệu.
2. Ngăn chặn: thu hồi bí mật, dừng dịch vụ nếu cần.
3. Xác định phạm vi qua nhật ký.
4. Khắc phục và kiểm tra lại.
5. Báo cho chủ dữ liệu và ghi bài học.

| Sự cố | Xử lý ngay |
|---|---|
| Lộ mật khẩu TBU | Chủ tài khoản đổi mật khẩu trên TBU. Báo quản trị TBU. Token TBU cũ có thể còn hiệu lực tới 10 ngày, cần TBU xác nhận cách thu hồi |
| Lộ khóa Service Account | Vô hiệu hóa khóa trong Google Cloud, tạo khóa mới, cập nhật `CDS_EE_KEY_FILE`, khởi động lại worker, kiểm tra nhật ký sử dụng |
| Lộ mật khẩu DB | Đổi mật khẩu, cập nhật `.env`, khởi động lại, kiểm tra kết nối lạ |
| Nghi ngờ phiên bị đánh cắp | Khóa tài khoản để hủy mọi phiên, đặt lại mật khẩu |
| Bí mật bị commit | Coi như đã lộ. Thu hồi trước, sau đó mới xóa khỏi lịch sử git |
| Máy chủ bị xâm nhập | Ngắt mạng, giữ log, đổi mọi bí mật, cài lại từ bản phát hành, phục hồi từ bản sao lưu sạch |
| Tệp độc làm tiến trình con lỗi | Giữ tệp để phân tích, cập nhật thư viện, kiểm tra các job cùng thời điểm |

Đầu mối liên hệ của TBU và thầy phụ trách: chưa xác định.

## 10. Checklist bàn giao cho TBU

- [ ] Đã có HTTPS trên subdomain.
- [ ] `CDS_COOKIE_SECURE=true`, `CDS_ALLOWED_ORIGIN` đúng.
- [ ] Cổng ứng dụng và cổng PostgreSQL không mở ra ngoài.
- [ ] Đã đổi mọi bí mật, không dùng lại khóa của giai đoạn máy riêng.
- [ ] Đã tạo tài khoản quản trị mới; đã xóa tài khoản thử.
- [ ] Dịch vụ chạy bằng tài khoản không phải admin.
- [ ] Sao lưu DB và `data/results/` đã chạy thử, phục hồi được.
- [ ] CI job `security` đạt trên tag phát hành.
- [ ] Mọi ca `TC-AUTH`, `TC-SEC` đạt.
- [ ] Đã thống nhất đầu mối xử lý sự cố.

## 11. Rủi ro còn lại và việc tồn đọng

| Mục | Mức | Trạng thái |
|---|---|---|
| Mật khẩu TBU đi qua hệ thống trong giai đoạn form | Trung bình | Chấp nhận tạm thời, hết khi có OAuth (TBD-19) |
| Cách TBU xác thực khi đọc API (TBD-18) | Trung bình | Còn mở; tạm dùng tài khoản do CLI cấp |
| Mật khẩu tài khoản TBU dùng để khảo sát đã được gửi qua chat | Cao | **Cần chủ tài khoản đổi mật khẩu** |
| Bản mẫu chấp nhận `.vrt` và không bảo vệ GET | Cao | Sửa khi chuyển sang bản 1.0.0 (SEC-01, SEC-16) |
| Repo đang ở chế độ private; TBU cần được cấp quyền đọc để pull code | Thấp | Thực hiện khi bàn giao |

## 11b. Sentinel-2 và khóa Earth Engine của người dùng

- Khóa service account do người dùng tự nhập (Hồ sơ), gửi qua HTTPS, mã hóa Fernet với khóa riêng từng người dùng (HKDF từ `CDS_SECRETS_KEY`, `info = earth-engine:<user_id>`); DB chỉ lưu bản mã, tên miền và dấu vân tay. Giải mã chỉ trong bộ nhớ tiến trình tính, truyền thẳng cho `ee.Initialize`, không ghi đĩa, không ghi log.
- `CDS_SECRETS_KEY` nằm trong `run.cmd` trên VPS (chỉ `SYSTEM` và `Administrators` ghi, `cdsapp` đọc). Mất khóa thì mọi bản mã đã lưu không giải mã được; lộ khóa kèm lộ DB thì giải mã được.
- API không bao giờ trả khóa; lỗi kiểm tra không phản chiếu nội dung gửi lên. Test: `tests_cds/test_secrets.py`, `tests_cds/test_sentinel2_security.py` (ngưỡng mây ngoài 0–100, AOI độc hại, khóa không lộ trong log và lỗi, danh sách tệp tải về cho phép).
- Cờ `CDS_ALLOW_INSECURE_SECRETS=1` bỏ chặn HTTP; chỉ dùng cho Docker thử cục bộ, không đặt trên VPS.
- Dữ liệu mẫu của thầy (`cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson`) được dùng theo cho phép của Boss; phần còn lại của repo `mau_S2` ở `sentinel2/` bị `.gitignore` chặn và không đưa lên GitHub.
- Rủi ro còn lại: Open-Meteo Marine là mô hình, không phải trạm đo; không dùng để dẫn đường.

## 12. Máy chủ VPS và các lỗ hổng đã biết (2026-11-10)

Cách dựng và biện pháp đã áp dụng trên VPS Windows nằm ở [Triển khai VPS](trien-khai-vps.md). Rủi ro còn lại:

| Mục | Mức | Trạng thái |
|---|---|---|
| Cổng RDP mở ra Internet, bị dò mật khẩu liên tục | Cao | Chấp nhận có điều kiện vì nhiều người dùng. Giảm bằng giới hạn IP nguồn hoặc đường hầm SSH |
| Tài khoản `Administrator` đã bị dò hàng nghìn lần | Cao | Cần tạo quản trị mới, thử SSH, rồi vô hiệu hóa tài khoản này |
| Web chạy HTTP trần, cookie và mật khẩu không mã hóa | Cao | Cần reverse proxy có chứng chỉ trước khi dùng rộng |
| Chưa giới hạn tốc độ đăng nhập trên web | Trung bình | Chưa làm |
| Ảnh tải lên không bị xóa sau khi tính, chưa có hạn mức dữ liệu | Trung bình | Người dùng có thể làm đầy đĩa. Đã có nút xóa từng việc |
| `run.cmd` trên VPS chứa mật khẩu CSDL | Thấp | Chỉ Administrators, SYSTEM, `cdsapp` đọc được |
| Khóa API Stitch đã lộ trong chat và terminal | Trung bình | Cần đổi khóa |
