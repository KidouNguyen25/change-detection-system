# Triển khai và vận hành trên VPS Windows

Ngày cập nhật 2026-11-11. Tài liệu này ghi lại cách hệ thống đang chạy trên VPS Windows của nhóm, cách thao tác hằng ngày và những bài học khi dựng. Hướng dẫn cài chung cho mọi máy nằm ở [Runbook](runbook.md).

Tài liệu không ghi địa chỉ IP, tên đăng nhập quản trị hay mật khẩu. Các giá trị đó nằm ngoài repo.

## 1. Hiện trạng

| Mục | Giá trị |
|---|---|
| Hệ điều hành | Windows, RAM 6 GB (thường trống dưới 1 GB), 3 lõi |
| Ứng dụng | `cds serve`, FastAPI trên cổng **8765**, HTTP trần, chưa có HTTPS |
| Cơ sở dữ liệu | PostgreSQL 18 có sẵn trên máy, **dùng chung** với GeoServer của thầy. CSDL `cds` thuộc vai trò `cds` |
| Phiên bản đang chạy | **v0.2.0** (gồm khóa API, đổi mật khẩu, flycam, UAV 1.1, ghi traceback, xóa ảnh gốc, timeout 120 phút). Triển khai 2026-11-11, commit `a025299` |
| Ổ đĩa | Ổ C còn khoảng **3,6 GB trống**; `C:\cds\data` đã **1,7 GB**. Chưa có cơ chế báo đĩa đầy |
| Cách chạy | Scheduled Task `CDSWeb`, chạy lúc khởi động máy, dưới tài khoản hạn chế `cdsapp` |

## 2. Bố cục thư mục

```text
C:\cds\
  app\        mã nguồn (giải nén từ tệp zip)
  data\       dữ liệu: jobs\<id>\in, jobs\<id>\out, server.log
  bin\uv.exe  trình quản lý môi trường
  python\     Python 3.12 do uv cài
  venv\       môi trường ảo
  run.cmd     lệnh khởi động, chứa chuỗi kết nối CSDL (mật khẩu) và CDS_SECRETS_KEY
  ee-service-account.json  (KHÔNG dùng theo quyết định Boss 2026-11-11; khóa EE chỉ nằm ở máy Boss, xem mục 9)
```

Quyền: chỉ `Administrators`, `SYSTEM` và `cdsapp` truy cập `C:\cds`. `cdsapp` chỉ đọc mã nguồn, được ghi vào `data\`. `run.cmd` chỉ `cdsapp` đọc được vì chứa mật khẩu CSDL.

Nội dung `run.cmd` (mật khẩu thật do script sinh ngẫu nhiên):

```bat
@echo off
set CDS_DATABASE_URL=postgresql://cds:<mật khẩu>@localhost:5432/cds
set CDS_DATA_DIR=C:\cds\data
set CDS_CLASS3_ENABLED=1
set CDS_SECRETS_KEY=<khóa chủ Fernet, xem mục 10>
set UV_PROJECT_ENVIRONMENT=C:\cds\venv
set UV_PYTHON_INSTALL_DIR=C:\cds\python
cd /d C:\cds\app
"C:\cds\bin\uv.exe" run --no-sync cds serve --host 0.0.0.0 --port 8765 >> C:\cds\data\server.log 2>&1
```

Tác vụ `CDSWeb` gọi `cmd /c C:\cds\run.cmd`, tự chạy lại tối đa 5 lần, mỗi lần cách 1 phút, không giới hạn thời gian chạy. Không phải dịch vụ Windows nên không có trong `services.msc`.

## 3. Thao tác hằng ngày

Chạy trong PowerShell quyền Administrator (qua RDP hoặc SSH).

Dừng, chạy, khởi động lại:

```powershell
Stop-ScheduledTask -TaskName CDSWeb
Start-ScheduledTask -TaskName CDSWeb
```

Nếu sau khi dừng cổng 8765 vẫn có tiến trình nghe, diệt tiến trình giữ cổng:

```powershell
Get-NetTCPConnection -LocalPort 8765 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

Kiểm tra:

```powershell
(Get-ScheduledTask -TaskName CDSWeb).State
Get-NetTCPConnection -LocalPort 8765 -State Listen
Invoke-RestMethod http://localhost:8765/api/health
Get-Content C:\cds\data\server.log -Tail 50 -Wait
```

Không bấm đúp `run.cmd` để chạy tay. Lệnh khi đó chạy dưới tài khoản của người bấm, và tranh cổng 8765 với bản đang chạy.

Trạng thái từng việc xem trên web, mục **Việc** (tiến độ, thông báo lỗi). Quản trị xóa được việc của người khác. Việc đang chạy không xóa được.

## 4. Triển khai bản mới

Quy trình đã chạy thử thành công với **v0.2.0** ngày 2026-11-11 (lần đầu chạy bị lỗi nên tự rollback; sau khi sửa thì lên được). Chạy từng bước và kiểm tra, không chạy một mạch.

1. Đóng gói mã nguồn thành tệp zip, bỏ `.git`, `.venv`, `data`, `tmp`, `.env`. Chép lên `C:\cds_deploy.zip` bằng `scp`.
2. Sao lưu CSDL bằng `pg_dump` vào `C:\cds_backup\cds_*.dump`. Chuyển mã cũ sang `C:\cds_backup\app_old_*`. **Không** sao lưu `C:\cds\data` (đã 1,7 GB).
3. `Stop-ScheduledTask -TaskName CDSWeb`.
4. Giải nén đè vào `C:\cds\app`.
5. Cài thư viện: đặt `UV_PROJECT_ENVIRONMENT=C:\cds\venv` và `UV_PYTHON_INSTALL_DIR=C:\cds\python`, chạy `C:\cds\bin\uv.exe sync --no-dev --python 3.12` trong `C:\cds\app`. Thêm `--extra model` khi dùng model ONNX cho flycam. `run.cmd` dùng `--no-sync`, nên bước này không được bỏ.
6. **Sau `uv sync` chạy bằng Administrator, `cdsapp` mất quyền đọc `C:\cds\venv`**; phải cấp lại quyền đọc, nếu không tác vụ báo `No module named 'cds'`. (Đây chính là nguyên nhân bản đầu sập lúc triển khai v0.2.0 và tự rollback; site ngừng khoảng 7 phút.)
7. `uv run --no-sync cds init-db` để tạo bảng mới (`api_keys`). Lệnh chạy lại được.
8. `Start-ScheduledTask -TaskName CDSWeb`, kiểm `/api/health` và `/openapi.json` (đủ 12 route), đăng nhập thử. Nếu lỗi, script tự rollback về mã cũ trong `C:\cds_backup\app_old_*`.
9. Đặt `cdsapp` có quyền ghi `C:\cds\data` (các tệp mới kế thừa quyền, cần kiểm tra sau khi giải nén).

Script triển khai lần đầu (`vps_deploy.ps1`) tạo tài khoản `cdsapp`, cài `uv` và Python, tạo CSDL, sinh `run.cmd`, tạo tài khoản web quản trị và đăng ký tác vụ. Script nằm ở thư mục `tmp/` trên máy phát triển, không thuộc repo. Cần mật khẩu superuser `postgres` của PostgreSQL, người chạy tự gõ khi được hỏi.

## 5. Bảo mật máy chủ

Máy bị dò mật khẩu RDP liên tục: hơn 10.000 lần đăng nhập sai trong 24 giờ, nhắm vào tài khoản `Administrator`. Các biện pháp đã áp dụng:

| Biện pháp | Chi tiết |
|---|---|
| Tường lửa | Mặc định chặn mọi kết nối vào. Cho phép `CDS-SSH-In` (22), `CDS-Web-In` (8765), `CDS-RDP-In` (3389) |
| SSH | Chỉ dùng khóa, tắt mật khẩu |
| RDP | Bật NLA. Đã mở lại theo quyết định chấp nhận rủi ro, vì thầy và người khác cần dùng |
| Khóa tài khoản | Sai 10 lần thì khóa 15 phút (cửa sổ 15 phút) |
| Dịch vụ | Tắt SMB, WinRM, NetBIOS, LLMNR, Print Spooler và các dịch vụ không dùng. Chặn SMB, RPC, WinRM từ Internet |
| Cập nhật | Windows Update tự động, Defender bật |
| Tài khoản chạy web | `cdsapp`, quyền thấp, không thuộc nhóm Remote Desktop Users |

Rủi ro còn lại:

- RDP mở ra Internet. Giảm rủi ro bằng cách giới hạn IP nguồn trong quy tắc `CDS-RDP-In`, hoặc đóng cổng 3389 rồi vào qua đường hầm SSH (`ssh -L 33890:localhost:3389 ...`, sau đó nối RDP tới `localhost:33890`). Đường hầm cho dùng Remote Desktop như thường, mà không mở 3389.
- Tài khoản `Administrator` đã bị dò rất nhiều. Việc còn lại: tạo tài khoản quản trị mới, thử đăng nhập bằng SSH, rồi `net user Administrator /active:no`.
- Web chạy HTTP trần. Mật khẩu và cookie đi trên đường truyền không mã hóa. Cần reverse proxy (Caddy hoặc nginx) có chứng chỉ trước khi dùng rộng.
- GeoServer và PostgreSQL dùng chung với thầy. Script khóa máy từng dừng cả hai dịch vụ. Hỏi thầy trước khi đổi hoặc tắt dịch vụ của GeoServer.

## 6. Bài học khi dựng

- **Shell của OpenSSH là `cmd`.** Lệnh một dòng có `|`, dấu ngoặc hoặc dấu nháy hỏng. Cách đúng: ghi script `.ps1`, `scp` lên, chạy `ssh ... powershell -NoProfile -ExecutionPolicy Bypass -File <tệp>`.
- **Tác vụ `CDSWeb` không khởi động** khi `cdsapp` thiếu quyền *Log on as a batch job*. Cách xử lý: thêm `cdsapp` vào nhóm `Performance Log Users`, rồi `Start-ScheduledTask -TaskName CDSWeb`.
- **Sửa tường lửa từ xa có thể tự khóa mình.** Script khóa tường lửa (`vps_lockdown.ps1`) xuất cấu hình cũ và hẹn tác vụ `FwRollback` khôi phục sau 10 phút. Chỉ hủy tác vụ sau khi một cửa sổ SSH mới vào được.
- **`cds create-user` treo khi pipe mật khẩu trên Windows**, vì dùng `getpass`. Chạy tương tác ở dấu nhắc.
- **PostgreSQL dừng và bị vô hiệu hóa** sau lần khóa máy đầu. Kiểm tra `Get-Service *postgres*` khi web báo `/api/health` lỗi `database`.
- **Sau `uv sync` bằng Administrator, cấp lại quyền đọc `C:\cds\venv` cho `cdsapp`.** `uv sync` tạo tệp `.pth` mới kế thừa quyền Administrator mà không thừa kế cho `cdsapp`; nếu thiếu quyền, tác vụ báo `No module named 'cds'`. Lần triển khai v0.2.0 đầu tiên sập đúng lỗi này và tự rollback; site ngừng khoảng 7 phút.
- Tài khoản dịch vụ chỉ nên có quyền đọc mã nguồn và ghi `data\`.

## 7. Xử lý sự cố nhanh

| Triệu chứng | Kiểm tra | Hướng xử lý |
|---|---|---|
| Web không mở | `(Get-ScheduledTask -TaskName CDSWeb).State`, `Get-NetTCPConnection -LocalPort 8765 -State Listen` | `Start-ScheduledTask`, đọc `server.log` |
| `/api/health` báo lỗi `database` | `Get-Service *postgres*` | Khởi động dịch vụ PostgreSQL |
| Việc `failed`, thông báo "Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu." | RAM trống, `server.log` | Xem mục 8 |
| Không đăng nhập được RDP | Có bị khóa tài khoản sau 10 lần sai không | Đợi 15 phút, hoặc mở khóa bằng `net user <tên> /active:yes` |
| Đĩa đầy | Kích thước `C:\cds\data\jobs` | Xóa việc cũ trên web (xem mục 8) |

## 8. Vấn đề đã biết

1. **Thông báo lỗi chung che nguyên nhân.** Khi tiến trình tính sập hoặc ném lỗi ngoài dự kiến, người dùng vẫn chỉ thấy "Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu." Traceback đầy đủ nay được ghi vào `server.log` (đầu ra của `cds serve`). Nguyên nhân hay gặp nhất là hết RAM với ảnh lớn: VPS thường trống dưới 1 GB, trong khi giới hạn mặc định là 16 triệu ô. Trên VPS này hiện **không** đặt biến môi trường `CDS_SO_O_TOI_DA`, nên dùng mặc định 16 triệu ô. Biến này không đặt thì mã dùng 16 triệu ô, nên máy phát triển không đổi kết quả.
   So sánh hồi quy cục bộ cùng ảnh nguồn: 16 triệu ô có RAM đỉnh 450 MB, sai số diện tích lớn nhất 23,13% và thời gian mỗi kịch bản 21,3–23,2 giây; 4 triệu ô giảm RAM còn 323 MB, thời gian 7,0–21,1 giây, nhưng sai số lớn nhất tăng lên 4.803,26% (+4.780,13 điểm phần trăm; kịch bản bóng, lớp 3). Nhiều mảng nhỏ không đặt được; số liệu giả lập, không đại diện cho VPS hay nghiệm thu thực địa.
2. **Không có hạn mức dữ liệu.** Ảnh gốc `data\jobs\<id>\in` được xóa ngay khi việc tính xong (`done`). Việc `failed` giữ lại ảnh gốc để tìm nguyên nhân, nên vẫn cần xóa việc bằng nút **Xóa việc** (xóa cả tệp trên đĩa). Việc chạy quá 120 phút bị dừng và báo lỗi. Chưa có xóa hàng loạt, hạn mức theo người dùng hay tự xóa kết quả cũ (xem [Trạng thái dự án](trang-thai-du-an.md)).
3. **Chưa có HTTPS.** Đăng nhập đã giới hạn tốc độ: 5 lần sai trong 15 phút theo từng cặp tên đăng nhập và địa chỉ, quá thì trả mã 429.
4. **VPS đang chạy v0.2.0**, khớp `main` tại thời điểm triển khai 2026-11-11 (commit `a025299`). Việc còn lại ngoài tầm nhóm: tài khoản quản trị mới, HTTPS, đổi khóa Stitch.

## 9. Earth Engine cho Sentinel-2 — chạy ở máy Boss/máy phát triển, chưa đưa lên VPS

**Quyết định của Boss 2026-11-11:** khóa Earth Engine chỉ nằm trên máy Boss, không đưa lên VPS và không gửi qua chat. Boss điền `CDS_EE_PROJECT` và `GOOGLE_APPLICATION_CREDENTIALS` (trỏ **đường dẫn** tới tệp JSON để ngoài repo, không dán nội dung khóa) vào `.env` ở gốc repo — file đã bị `.gitignore` chặn. Nhóm đọc đúng đường dẫn đó để chạy kiểm thử; Sentinel-2 **chưa chạy trên VPS**. VPS giữ bản **v0.2.0** hiện tại.

Kiểm kết nối 2026-11-11: VPS phân giải được `earthengine.googleapis.com` và kết nối TCP 443 thành công — chỉ cần khi nào Boss đổi quyết định cho phép đưa Sentinel-2 lên VPS; hiện **không** mở thêm tường lửa, không đặt khóa trên VPS.

Các bước cho máy phát triển (khi Boss đã điền `.env`):

1. Tạo service account trong project Google Cloud đã bật Earth Engine API; cấp quyền **đọc** (không ghi) thư mục asset `RNM_TB_UAV2026` cho service account (hoặc người dùng của khóa đó). Hạn chế quyền ở mức tối thiểu.
2. Tạo khóa JSON, đặt ngoài repo; điền `CDS_EE_PROJECT` và `GOOGLE_APPLICATION_CREDENTIALS=<đường dẫn JSON>` vào `.env` (xem `.env.example`). Không commit, không dán nội dung khóa.
3. Cài extra: `uv sync --extra earth-engine` (kèm `--extra model` nếu dùng model flycam).
4. Khi mã Sentinel-2 thiếu cấu hình (không có `CDS_EE_PROJECT` hoặc đường dẫn khóa), pipeline ném lỗi riêng (`EarthEngineNotConfigured`) và API trả `503` thông báo tiếng Việt rõ ràng — không đọc hay in nội dung tệp khóa.
5. `.gitignore` của repo đã chặn `.env`, `.env.*` (trừ `.env.example`), `*.pem`, `*.key`, `service-account*.json`, `*-service-account.json`.

Nếu sau này Boss đổi quyết định cho đưa Sentinel-2 lên VPS: cần service account/khóa riêng trên VPS (đặt `C:\cds\ee-service-account.json`, `icacls /inheritance:r` chỉ `cdsapp` đọc), thêm hai biến `set` vào `run.cmd` (không đặt `CDS_SO_O_TOI_DA`), chạy `uv sync --no-dev --extra earth-engine --python 3.12`, cấp lại quyền đọc `C:\cds\venv` cho `cdsapp` (mục 4) rồi khởi động lại `CDSWeb`. Khi lộ khóa: thu hồi trong Google Cloud Console, tạo khóa mới và cập nhật `.env` (hoặc `C:\cds\ee-service-account.json`) như trên.

## 10. Tính năng "người dùng tự nhập khóa Earth Engine": CDS_SECRETS_KEY và HTTPS

Tính năng mới cho phép mỗi người dùng tự nhập service-account JSON trên web (`PUT /api/profile/earth-engine`); server mã hóa bằng thư viện `cryptography` (Fernet) và lưu vào CSDL (bảng `user_secrets`); worker giải mã trong bộ nhớ khi chạy job. **Khóa chủ mã hóa nằm ngoài CSDL**, trong biến môi trường `CDS_SECRETS_KEY` — mất khóa chủ thì mọi bản mã đã lưu đều không giải mã được.

Sinh khóa chủ (32 byte, urlsafe base64 — chính là định dạng Fernet key):

```powershell
C:\cds\python\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Cách đặt trên VPS:

1. Sinh khóa như trên, **không** dán vào chat/repo/log.
2. Thêm vào `C:\cds\run.cmd`: `set CDS_SECRETS_KEY=<khóa vừa sinh>`. `run.cmd` đã bị chặn ACL chỉ `cdsapp` đọc (nó chứa mật khẩu CSDL) — giữ nguyên.
3. Thiếu `CDS_SECRETS_KEY`: API trả `503` rõ ràng cho mọi thao tác khóa (`PUT`/`GET`/`DELETE /api/profile/earth-engine`), không lưu gì. Đây là hành vi có chủ đích, không phải lỗi.
4. Không đặt `CDS_SECRETS_KEY` trong `.env.example` hay repo. Trên máy phát triển, đặt tạm vào `.env` (đã bị `.gitignore` chặn).
5. Đổi `CDS_SECRETS_KEY` sau này: mọi khóa đã lưu trong CSDL thành rác (không giải mã được). Giữ khóa chủ ổn định và sao lưu an toàn (cũng như mất CSDL). Nếu cần xoay khóa, phải giải mã lại toàn bộ bằng khóa cũ rồi mã hóa lại bằng khóa mới trước khi thay — hiện chưa có công cụ, phải làm thủ công.

HTTPS — bắt buộc trước khi mở tính năng này cho người dùng qua mạng:

Thử Docker cục bộ có thể đặt `CDS_ALLOW_INSECURE_SECRETS=1` để cho phép tải khóa qua HTTP. Chỉ dùng khi thử cục bộ; không đặt biến này trên VPS hoặc HTTP công khai. Khi không đặt biến, API giữ chặn HTTP ngoài loopback.

Máy hiện chạy **HTTP trần**; khóa JSON gõ vào web sẽ đi không mã hóa trên đường truyền. Đề xuất (Boss duyệt):

1. Server từ chối `PUT /api/profile/earth-engine` (và mọi thao tác khóa) khi request không phải HTTPS, trừ `localhost`/`127.0.0.1` để dev. (Nhóm tự cài vào API.)
2. Trước mặt `cds serve` đặt reverse proxy có TLS. Phương án đơn giản nhất là **Caddy** (tự lấy chứng chỉ Let's Encrypt, tự gia hạn):
   - Cần một tên miền trỏ về IP VPS (A record) và cổng 443 mở. Máy dùng chung với thầy (GeoServer/PostgreSQL): **hỏi thầy trước khi mở tường lửa/đụng 443**, theo đúng quy ước đã áp dụng ở mục 5.
   - Tường lửa: thêm luật `CDS-HTTPS-In` (TCP 443) cho phép vào; `CDS-Web-In` (8765) có thể thu hẹp chỉ còn localhost sau khi Caddy chạy.
   - `Caddyfile` tối thiểu: `ten-mien.cua.ban { reverse_proxy 127.0.0.1:8765 }`, chạy như dịch vụ Windows.
   - Kiểm sau khi bật: `curl -I https://ten-mien.cua.ban/api/health` → 200; đăng nhập và thử `PUT` khóa qua HTTPS.
   - Phương án thay thế: nginx + certbot trên Windows, cấu hình phức tạp hơn — chỉ chọn nếu thầy không muốn Caddy.
3. Chưa có tên miền/HTTPS: chỉ dùng tính năng nội bộ qua `localhost`, không mở cho người dùng thật.
4. Reverse proxy phải bảo toàn scheme và địa chỉ khách công khai: `X-Forwarded-Proto` và `X-Forwarded-For` (Caddy mặc định gửi cả hai; nginx cần `proxy_set_header` cho cả hai). API đọc client từ các header này, nên proxy làm mất/sai header thì request HTTPS có thể bị coi là HTTP và bị chặn.

Bắt buộc đi kèm reverse proxy (theo duyệt của @Evita 2026-11-11):

1. **Proxy chuyển hướng HTTP sang HTTPS.** Nếu proxy không tự redirect, request HTTP từ ngoài sẽ đi qua proxy tới CDS; vì CDS chạy cùng máy với proxy (peer luôn là `127.0.0.1`) nên mọi kiểm tra "loopback được phép dùng HTTP" đều cho qua — phải chặn ngay từ tầng proxy, không dựa vào API. Caddy tự redirect khi site có HTTPS; nginx phải cấu hình `return 301 https://...` cho server cổng 80.
2. **CDS chỉ nghe `127.0.0.1:8765`.** Đổi `run.cmd` từ `--host 0.0.0.0` thành `--host 127.0.0.1` khi bật proxy. Cổng 8765 tuyệt đối không mở ra ngoài: thu hẹp luật tường lửa `CDS-Web-In` (gỡ hẳn, hoặc giới hạn chỉ localhost/IP nội bộ) sau khi proxy chạy.
3. **Header forwarding cho uvicorn.** `cds serve` gọi `uvicorn.run(...)` không truyền cờ, nên dùng mặc định: `proxy_headers=True` và `forwarded_allow_ips` mặc định là `$FORWARDED_ALLOW_IPS` hoặc `127.0.0.1,::1` (uvicorn 0.54.0). Proxy chạy **cùng máy** (Caddy/nginx + CDS trên VPS này) là đúng mặc định, không cần sửa mã. Nếu proxy ở **máy khác**, phải đặt biến `FORWARDED_ALLOW_IPS=<IP proxy tin cậy>` (danh sách IP, **không** dùng `*` trừ khi dải tin cậy) trước khi chạy `cds serve`, hoặc chạy uvicorn trực tiếp với `--proxy-headers --forwarded-allow-ips=<IP proxy>`. Không chia sẻ header forwarding cho nguồn không tin cậy.
4. **Thứ tự khi deploy HTTPS:** sinh khóa chủ → sửa `run.cmd` (`CDS_SECRETS_KEY` + `--host 127.0.0.1`) → cấu hình proxy (redirect HTTP→HTTPS, header forwarding) → thu hẹp tường lửa 8765 → mở 443 (hỏi thầy trước, mục 5) → khởi động lại `CDSWeb` → kiểm bằng `curl -I https://<tên-miền>/api/health` và thử `PUT` khóa qua HTTPS (phải đi qua proxy, không gọi thẳng 8765).

Khi deploy bản mới có Sentinel-2/EE: dùng `uv sync --no-dev --extra earth-engine --python 3.12` (kèm `--extra model` nếu cần). **Lưu ý:** `uv sync` mặc định (không có `--extra`) sẽ **gỡ** các gói chỉ thuộc extra — đừng để deploy script làm mất `earthengine-api` đang cài (xem mục 4 và 9).

## 11. Kế hoạch HTTPS: sslip.io + Caddy (chưa triển khai)

**Trạng thái:** mới là kế hoạch. Chưa cài Caddy, chưa mở cổng, chưa sửa `run.cmd`. Chỉ triển khai sau khi được thầy đồng ý (VPS dùng chung với GeoServer/PostgreSQL) và @Evita duyệt.

**Vì sao dùng sslip.io:** VPS không có tên miền của nhóm. `103-180-134-65.sslip.io` là địa chỉ sẵn có trỏ A về IP VPS, không cần đăng ký DNS, đủ điều kiện để Let's Encrypt cấp chứng chỉ hợp lệ (trình duyệt không cảnh báo). Caddy tự lấy và tự gia hạn chứng chỉ.

**Cổng cần mở (tường lửa):** chỉ `80` và `443`.
- `80`: Caddy dùng cho HTTP→HTTPS redirect và xác thực Let's Encrypt (HTTP-01 challenge).
- `443`: HTTPS công khai.
- Cổng `8765` (CDS) phải đóng hẳn từ Internet sau khi proxy chạy (thu hẹp/gỡ luật `CDS-Web-In`, xem dưới).
- GeoServer/PostgreSQL: không mở, không đóng, không đổi cấu hình.

**Kiến trúc mong muốn:** `Internet → Caddy (443/80) → CDS (127.0.0.1:8765)`. CDS không còn nghe trực tiếp địa chỉ public.

**`Caddyfile` tối thiểu** (Windows, chạy Caddy như Scheduled Task hoặc Windows Service dưới `SYSTEM`/Administrator, không đổi tài khoản chạy CDS):

```caddyfile
103-180-134-65.sslip.io {
    reverse_proxy 127.0.0.1:8765
}
```

Caddy mặc định gửi `X-Forwarded-Proto` và `X-Forwarded-For` khi reverse proxy (không cần `header_up` thêm), và tự chuyển hướng `http://…` sang `https://…` cho cùng site.

**Sửa `run.cmd` khi bật proxy:** đổi `--host 0.0.0.0` thành `--host 127.0.0.1` (giữ `--port 8765` và các biến `CDS_DATABASE_URL`, `CDS_SECRETS_KEY`, …). Sao lưu `run.cmd` trước khi sửa: `Copy-Item C:\cds\run.cmd C:\cds\run.cmd.bak-2026XXXX`.

**Thứ tự triển khai (chỉ làm sau khi thầy đồng ý):**
1. Sao lưu `C:\cds\run.cmd`; kiểm `nslookup 103-180-134-65.sslip.io` trỏ đúng IP VPS.
2. Thêm hai luật tường lửa: `CDS-HTTP-In` (TCP 80) và `CDS-HTTPS-In` (TCP 443) cho phép mọi nguồn (để Let's Encrypt và người dùng truy cập). Không mở GeoServer/PostgreSQL.
3. Sửa `run.cmd`: `--host 127.0.0.1`.
4. Cài/đặt Caddy cho Windows (ví dụ `caddy.exe` đặt dưới `C:\cds\caddy\`), ghi `Caddyfile` như trên.
5. Khởi động lại `CDSWeb` (`Stop-ScheduledTask`/`Start-ScheduledTask`) để đọc `run.cmd` mới; kiểm `Get-NetTCPConnection -LocalPort 8765` chỉ nghe loopback; kiểm `Invoke-RestMethod http://localhost:8765/api/health` → ok.
6. Chạy Caddy (`caddy run --config C:\cds\caddy\Caddyfile` để thử, sau đó chuyển thành service/Scheduled Task tự chạy khi máy bật). Theo dõi log Caddy cho tới khi chứng chỉ được cấp thành công.
7. Kiểm từ máy ngoài: `curl -I https://103-180-134-65.sslip.io/api/health` → `HTTP/2 200`; mở trình duyệt, không còn cảnh báo chứng chỉ.
8. Thu hẹp `CDS-Web-In`: gỡ hẳn hoặc đổi thành `127.0.0.1`/dải nội bộ. Sau bước này, gọi thẳng `http://IP:8765` từ ngoài phải thất bại — đúng thiết kế.
9. Thử `PUT /api/profile/earth-engine` qua HTTPS từ máy Boss để xác nhận khóa được mã hóa và truyền qua TLS (dùng khóa giả, không in nội dung).

**Kiểm bắt buộc `X-Forwarded-Proto`:** Caddy gửi `X-Forwarded-Proto: https`. uvicorn (CDS) chạy cùng máy với mặc định `proxy_headers=True` và `forwarded_allow_ips=127.0.0.1,::1`, nên request HTTPS qua Caddy được uvicorn nhận đúng scheme. Nếu proxy đặt ở máy khác, phải đặt `FORWARDED_ALLOW_IPS=<IP proxy tin cậy>` trước khi chạy CDS — không dùng `*`. Kiểm bằng `curl -v https://…/api/health` và xem CDS không từ chối vì "HTTP ngoài loopback".

**Rollback (quay lui):**
1. `Stop-ScheduledTask -TaskName CDSWeb`; dừng/gỡ Caddy (`Stop-ScheduledTask` hoặc `Stop-Service` nếu cài service; xóa luật `CDS-HTTP-In` và `CDS-HTTPS-In`).
2. Khôi phục `run.cmd` từ bản sao lưu (`Copy-Item …bak… C:\cds\run.cmd -Force`).
3. Thu hẹp tạm `CDS-Web-In` về `0.0.0.0` (hoặc mở lại 8765 tạm thời).
4. `Start-ScheduledTask -TaskName CDSWeb`; kiểm `Invoke-RestMethod http://localhost:8765/api/health` → ok và web mở được ở `http://<IP>:8765`.
5. Nếu lỗi DB: `Get-Service *postgres*` khởi động dịch vụ; nếu `.pth` mất quyền: cấp lại quyền đọc `C:\cds\venv` cho `cdsapp` (mục 4), rồi khởi động lại.
6. Chỉ gỡ Caddy khi 8765 đã xanh, để không mất truy cập ngoài khi rollback.

**Tin nhắn Boss gửi thầy (xin phép mở 80/443):**

> Chào thầy. Em muốn cài Caddy reverse proxy cho CDS trên VPS dùng chung. Em xin phép mở hai cổng 80 và 443, trỏ `103-180-134-65.sslip.io` về VPS để Let's Encrypt cấp chứng chỉ tự động. GeoServer và PostgreSQL không đổi cấu hình, không mở/đóng cổng nào của thầy; CDS sẽ chỉ nghe `127.0.0.1:8765`, không lộ cổng ra ngoài. Không ảnh hưởng dịch vụ của thầy. Nhờ thầy đồng ý trước khi em thao tác.

**Việc chưa làm (không triển khai khi chưa có duyệt):** cài Caddy, mở 80/443, sửa `run.cmd`, thu hẹp 8765.

## 11. Trạng thái triển khai Sentinel-2 (2026-11-13) và cách triển khai lại

- Địa chỉ: `https://103-180-134-65.sslip.io` (Caddy tự cấp chứng chỉ Let's Encrypt, `http` tự chuyển sang `https`). CDS chỉ nghe `127.0.0.1:8765` sau Caddy; cổng 8765 không còn mở ra ngoài, luật tường lửa `CDS-Web-In` đã gỡ. Luật `CDS-HTTPS-In` mở TCP 80 và 443.
- Luật 80/443 có sẵn của Windows chỉ áp cho dịch vụ IIS hệ thống nên không đủ; phải thêm luật theo cổng.
- `run.cmd` đặt `PROJ_LIB`, `PROJ_DATA`, `GDAL_DATA` trỏ vào `proj_data`/`gdal_data` của rasterio, vì biến hệ thống `PROJ_LIB` trỏ vào PostGIS 3.6 (lệch phiên bản) gây `CRSError: The EPSG code is unknown`.
- `CDS_SECRETS_KEY` nằm trong `run.cmd` (chỉ `SYSTEM`, `Administrators` ghi, `cdsapp` đọc). Mất khóa này thì mọi khóa Earth Engine đã lưu không giải mã được. Không bật `CDS_ALLOW_INSECURE_SECRETS` trên VPS.
- Triển khai lại: `git archive --format=zip HEAD -o cds_deploy_new.zip`, chép lên `C:\cds_deploy_new.zip` và chép `scripts/deploy-vps.ps1` lên VPS, chạy `powershell -File deploy-vps.ps1` bằng quản trị viên. Script kiểm ổ đĩa/PostgreSQL/health, sao lưu CSDL và `run.cmd` vào `C:\cds_backup`, `uv sync --extra earth-engine`, `init-db`, cấp lại quyền `cdsapp` cho `venv`, kiểm health và route Sentinel-2; lỗi thì tự quay lui.
- Nếu phiên SSH bị ngắt giữa chừng, script vẫn chạy tiếp trên VPS; kiểm bằng `Get-ScheduledTask CDSWeb` và `/api/health`, không chạy lại.
