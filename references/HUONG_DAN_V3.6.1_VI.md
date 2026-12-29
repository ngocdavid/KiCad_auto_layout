> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

# KiCad Auto Layout V3.6.1 — Stability & Compatibility Edition

Bản vá bảo trì của V3.6. Giữ nguyên tên Skill, 5 Stage, 321 tiêu chí nền + 136 tiêu chí ngoại vi, 25 nhóm xung đột, 25 họ giao tiếp, 450 mục biến thể, 9 calculator và giới hạn routing hiện hành. Schema evidence vẫn là V3.6; không có cờ `--v361` thay thế `--v36`.

## 1. Cài đặt

Sao lưu Skill V3.6, sau đó giải nén ZIP vào thư mục `.agents/skills/` để có thư mục `kicad-auto-layout/`. Thay toàn bộ thư mục Skill, không trộn file cũ và mới. Thực hiện trên bản sao dự án. Không để khóa riêng Ed25519 trong vùng ghi của Agent.

### Windows PowerShell

```powershell
cd .agents/skills/kicad-auto-layout
.\scripts\bootstrap.ps1
$env:PCB_AGENT_KICAD_PYTHON = 'C:\path\to\KiCad\python.exe'
$env:PCB_AGENT_NATIVE_TIMEOUT = '900'
$env:PCB_AGENT_REQUIRE_V36 = '1'
.\.venv\Scripts\python.exe scripts\doctor.py --require-native
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Thay đường dẫn KiCad Python bằng đường dẫn thật, đảm bảo `kicad-cli` trong PATH. Nếu chính sách thực thi PowerShell không cho chạy script, thực hiện thủ công `python -m venv .venv` rồi dùng `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Không thay đổi chính sách hệ thống chỉ để chạy Skill.

### Linux/macOS

```bash
cd .agents/skills/kicad-auto-layout
sh scripts/bootstrap.sh
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
export PCB_AGENT_NATIVE_TIMEOUT=900
export PCB_AGENT_REQUIRE_V36=1
.venv/bin/python scripts/doctor.py --require-native
.venv/bin/python -m unittest discover -s tests -q
```

Thay `/usr/bin/python3` bằng interpreter thực sự có `pcbnew`. Python core từ 3.10 trở lên, `cryptography` trong venv. `doctor` kiểm tra môi trường, không xác nhận tương thích toàn bộ. Thiết lập khóa công khai tin cậy theo hướng dẫn V3.6 cũ. Sử dụng đường dẫn tuyệt đối khi chạy từ project khác.

## 2. Dự án V3.6 đang sử dụng

Chạy `python scripts/workflow.py --project PROJECT status` trên bản sao, với public trust anchor đúng. Không bắt buộc khởi tạo lại nếu evidence và chữ ký hiện có vẫn xác minh được. Nếu manifest cũ có khóa đường dẫn Windows không chuẩn hoặc không còn xác minh được, xác định nguyên nhân trước. Sau khi người phụ trách đồng ý, chạy:

```bash
python scripts/workflow.py --project PROJECT reapprove-v361
```

Lệnh này sao lưu nguyên byte manifest cũ tại `.pcb-agent-evidence/pre-v361-manifest.json`, xóa tham chiếu evidence và chữ ký đang hoạt động, giữ nguyên schematic, PCB và snapshot cũ. Tạo lại evidence và phê duyệt từ Stage 1. Không chỉnh tay JSON đã ký. Không dùng `init` đè dự án hiện hữu. Nếu đang dùng schema V3.5, thực hiện `upgrade-v36` theo hướng dẫn cũ trước.

Tên đường dẫn được chuẩn hóa thành POSIX; SHA-256 chỉ đồng nhất giữa hệ điều hành khi đường dẫn tương ứng và nội dung byte thực tế giống nhau. Bản vá không tự đổi LF/CRLF hay chuẩn hóa Unicode tên file đã ký.

## 3. Xử lý Courtyard

```bash
python scripts/placement_geometry_export.py PROJECT/board.kicad_pcb -o review/geometry.json
```

Exporter sẽ kiểm tra và xây dựng cache courtyard khi API hỗ trợ. Nếu thiếu polygon thật, chế độ mặc định vẫn chặn. Có thể chạy `--allow-fallback` để xem chẩn đoán, không dùng kết quả ấy để tối ưu placement. Logo, fiducial, lỗ bắt vít, jumper hàn không tự động được miễn trừ dựa vào tên hay cờ loại khỏi BOM.

Nếu xác minh một footprint đặc biệt thực sự không cần courtyard chuẩn, chuẩn bị file exception có schema `kicad-courtyard-exceptions-v361`, SHA-256 board, ref, category, source, rationale và local_envelope_mm theo mẫu trong `references/STABILITY_V361_GUIDE.md`. Vùng khai báo phải bao toàn bộ bounding box quan sát được, xét thêm đầu vít, thao tác, vùng quang học nếu có. Export với `--exceptions reviewed.json`. Footprint được khóa, vùng trở thành vật cản trên cả hai mặt; không phải chứng nhận DRC hoặc miễn kiểm tra cơ khí.

## 4. Timeout và lỗi native

Mặc định 900 giây cho mỗi native worker, cấu hình `PCB_AGENT_NATIVE_TIMEOUT` từ lớn hơn 0 đến 3600. Khi timeout, tiến trình bị dừng và candidate không được chấp nhận. Linux/macOS dừng process group; Windows thử dừng cây tiến trình bằng taskkill và có cơ chế dừng trực tiếp worker, chưa kiểm nghiệm Windows thực tế. Đầu ra file của worker export/board_io được ghi tạm và chỉ công bố khi thành công. Nếu file đầu ra cũ còn tồn tại sau lỗi, không dùng làm evidence của lượt chạy mới. Candidate import lỗi được đánh dấu `REJECTED_CANDIDATE.txt`; workflow chặn bản sao đó. Tạo bản sao sạch để thử lại; không xóa marker để vượt kiểm tra.

## 5. Kiểm tra trên board thực tế

Chọn bản sao StickHub, RoyalBlue54L-Feather, video hoặc dự án riêng:

```bash
python scripts/native_smoke_v361.py PROJECT/board.kicad_pcb -o review/native-smoke.json
```

Smoke test ghi nhận thực thi trích xuất courtyard, routing, track metrics và DRC JSON; kiểm tra byte PCB không đổi. `EXECUTED` không đồng nghĩa DRC đạt. Không thay cho ERC/DRC đầy đủ, schematic parity, đánh giá kỹ thuật và phê duyệt của người dùng. Compiler vẫn chỉ chấp nhận KiCad 8/9; chưa công bố hỗ trợ native KiCad 10.

## 6. Prompt sử dụng

Tiếp tục dùng 15 prompt V3.6. Đặt thêm đoạn này trước P00:

> Sử dụng kicad-auto-layout V3.6.1, đọc references/STABILITY_V361_GUIDE.md và chạy doctor.py. Kiểm tra trạng thái evidence và chữ ký trước khi thay đổi. Nếu gặp manifest Windows không xác minh được, không chỉnh JSON đã ký; báo cáo và chỉ chạy reapprove-v361 trên bản sao khi người dùng chấp thuận. Dùng native worker có timeout. Không miễn courtyard dựa vào cờ BOM/POS; không dùng REVIEW_ONLY cho tối ưu. Giữ nguyên --v36, 5 Stage và các điều kiện fail-closed; không tự ý mở rộng router hoặc vượt cổng phê duyệt.

## 7. Giới hạn bản phát hành

397/397 unit tests đạt trên Linux Python 3.13.5, gồm 371 test kế thừa và 26 test mới (fixture và tiến trình con giả lập). Chưa kiểm thử thực tế Windows/macOS, KiCad 8/9/10, SWIG hoặc ba board mẫu. CI đa nền tảng được cung cấp nhưng chưa chạy. Việc tái cấu trúc Agent, phân Stage cho 136 tiêu chí, carry-forward ledger, compiler KiCad 10, fanout và multi-layer router không thuộc bản vá này.
