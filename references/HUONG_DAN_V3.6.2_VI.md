> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

# Hướng dẫn KiCad Auto Layout V3.6.2

**Native Runtime Reliability Edition** — Bản vá kế thừa V3.6.1. Giữ nguyên 457 tiêu chí kỹ thuật, 25 nhóm xung đột, schema V3.6, năm giai đoạn phê duyệt và phạm vi router. Không cần khởi tạo lại dự án chỉ vì nâng cấp. Kiểm tra `workflow.py --project PROJECT status` và tính hợp lệ của evidence; không chỉnh manifest đã ký. Chỉ yêu cầu phê duyệt lại khi bằng chứng không còn hợp lệ.

## 1. Cài đặt trên Windows

Sao lưu Skill cũ và dự án. Giải nén thư mục `kicad-auto-layout` thay cho bản V3.6.1. Từ thư mục Skill, chạy PowerShell:

```powershell
.\scripts\bootstrap.ps1 -Python "C:\Python312\python.exe"
$env:PCB_AGENT_KICAD_PYTHON = "C:\path\to\KiCad\python.exe"
$env:PCB_AGENT_NATIVE_TIMEOUT = "120"
$env:PCB_AGENT_NATIVE_LOG_DIR = "D:\KiCadSkillLogs"
$env:PCB_AGENT_REQUIRE_V36 = "1"
.\.venv\Scripts\python.exe scripts\doctor.py --require-native
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Thay đường dẫn minh họa bằng đường dẫn thực. Có thể không chỉ định `-Python` để script tự dò. Nếu chỉ định interpreter nhưng không hợp lệ, script báo lỗi thay vì âm thầm chọn bản khác. Log nên nằm ngoài dự án đã ký. Timeout 120 giây là ví dụ; mặc định 900 giây.

## 2. Cài đặt Linux

```bash
sh scripts/bootstrap.sh
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
export PCB_AGENT_REQUIRE_V36=1
.venv/bin/python scripts/doctor.py --require-native
.venv/bin/python -m unittest discover -s tests -v
```

Interpreter KiCad phải import được `pcbnew`; không cài thư viện ký vào Python KiCad nếu không cần.

## 3. Nghiệm thu trên Windows + KiCad 10.0.8

Chạy trên bản sao của từng dự án StickHub, video và RoyalBlue54L-Feather. Ví dụ:

```powershell
.\.venv\Scripts\python.exe scripts\native_smoke_v362.py "D:\Boards\StickHub\StickHub.kicad_pcb" -o "D:\KiCadSkillLogs\StickHub-v362.json"
.\.venv\Scripts\python.exe scripts\doctor.py --require-native --probe-board "D:\Boards\StickHub\StickHub.kicad_pcb" -o "D:\KiCadSkillLogs\doctor-v362.json"
```

Tạo thư mục log/output trước khi chạy. Nếu CLI không nằm trong PATH, truyền `--kicad-cli` với đường dẫn thực. Lặp lại với hai board còn lại. Kiểm tra `validated`, `source_unchanged`, bốn mục trong `checks`, số footprint/pad/net/via/track, `unverified_refs`, số vi phạm DRC và file chẩn đoán. Mã thoát 0 chỉ xác nhận smoke test hợp lệ, không chứng nhận PCB đạt DRC hay SI/PI/EMC. Board có courtyard chưa xác minh không được đưa vào tối ưu placement. Nếu timeout, ghi nhận lỗi, không sử dụng output cũ. Không vô hiệu hóa assertion để hợp thức hóa bằng chứng. Chế độ `PCB_AGENT_NATIVE_DISABLE_ASSERTS=1` chỉ để chẩn đoán, từ chối mọi kết quả worker thay vì xuất artifact được chấp nhận.

## 4. Prompt khởi tạo bổ sung

Sử dụng `kicad-auto-layout` V3.6.2. Đọc `references/NATIVE_RUNTIME_V362_GUIDE.md` và tài liệu V3.6.1 trước khi thực hiện công việc native. Chạy doctor và smoke test trên bản sao board; phân biệt lỗi runtime, thiếu API, timeout, lỗi hình học và DRC. Không tự sửa các evidence đã ký, không nới lỏng constraints, không dùng kết quả smoke làm chứng nhận thiết kế. Duy trì `--v36`, 5 Stage và phê duyệt Ed25519 của người dùng. Tiếp tục dùng 15 prompt V3.6.

## 5. Kết quả và giới hạn

414/414 kiểm thử Python đạt trên Linux, trong đó 17 test mới. Đã kiểm thử luồng export có net, footprint hai mặt, courtyard thiếu, via theo lớp, legacy API, Path qua subprocess, log lỗi/timeout, kiểm tra cấu trúc smoke report. 32 tệp catalog/interface/conflict giữ nguyên theo byte. Một test cũ được sửa để kiểm tra lời gọi cache nội bộ thay cho API copy công khai. Quét symtable 115 tệp Python không phát hiện global name chưa định nghĩa; compileall đạt. Chưa chạy Ruff vì không cài được trong môi trường này; đã đưa vào CI. Chưa chạy PowerShell, Windows, KiCad thật hoặc ba board nói trên. Không tuyên bố compiler KiCad 10 được hỗ trợ. V3.7 và V3.8 vẫn chưa triển khai.
