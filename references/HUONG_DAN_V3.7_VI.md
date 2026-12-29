# Hướng dẫn KiCad Auto Layout V3.7.0 Stable

**Unified Architecture & Agent Efficiency Edition — V3.7.0.** Các đoạn RC1–RC4 dưới đây mô tả lịch sử. Chính sách hiện hành nằm trong `policy/CURRENT_POLICY.md` và `references/V37_STABLE_RELEASE.md`. Theo kết quả nghiệm thu RC2 do người dùng cung cấp, Windows + KiCad 10.0.8 đã chạy 457/457 unit tests, đọc được các PCB mẫu và đạt 12/12 native DRC base controls. RC3 tinh chỉnh vận hành; RC4 bổ sung 14 fixture và runner nghiệm thu đầy đủ. Chưa có KiCad CLI trong môi trường đóng gói RC4 để chạy lại native. Không sử dụng kết quả fixture để chứng nhận PCB thật. Các catalog gốc 457 tiêu chí và 25 nhóm xung đột được giữ nguyên.

## 1. Cài đặt
Sao lưu Skill và dự án. Giải nén ZIP vào `.agents/skills/kicad-auto-layout`. Windows: `py -3 scripts/bootstrap.py`; Linux/macOS: `python3 scripts/bootstrap.py`. Có thể dùng `--python PATH --venv PATH --dev`; không thay đổi ExecutionPolicy. Sau đó sử dụng `.venv/Scripts/python.exe` (Windows) hoặc `.venv/bin/python` (Linux/macOS) thay cho `python` trong các ví dụ. Thiết lập `PCB_AGENT_KICAD_PYTHON` trỏ tới Python có pcbnew, `PCB_AGENT_NATIVE_TIMEOUT`, `PCB_AGENT_NATIVE_LOG_DIR` theo hướng dẫn V3.6.2. Khóa ký riêng nằm ngoài phạm vi ghi Agent; public key nằm ở vị trí tin cậy.

```bash
python scripts/doctor.py
python scripts/static_quality_v362.py
python -m unittest discover -s tests -v
```

## 2. Chọn schema
Dự án V3.6 hiện có tiếp tục dùng `--v36`; không cần reset phê duyệt chỉ vì cài Skill. Dự án thử nghiệm V3.7 mới: `python scripts/skillctl.py --project PROJECT init --v37`. `workflow.py init` không có cờ vẫn tạo V3.6 nhằm bảo toàn API cũ. Đặt `PCB_AGENT_REQUIRE_V37=1` trong môi trường tin cậy sau khi khởi tạo V3.7. Không cho Agent thay đổi biến này.

Chuyển đổi trên bản sao, do người quản lý chủ động thực hiện: `python scripts/workflow.py --project PROJECT upgrade-v37`. Trước chuyển đổi phải dùng môi trường xác minh legacy V3.6 (chưa bật REQUIRE_V37); xác minh mọi phê duyệt hiện có. Bản gốc lưu `.pcb-agent-evidence/pre-v37-manifest.json`, giữ các snapshot cũ. Manifest mới không sao chép chữ ký hoặc evidence đang hoạt động; tạo lại và duyệt đủ 5 Stage. Bật REQUIRE_V37 sau chuyển đổi. Không tự động chuyển đổi dự án đang sản xuất.

## 3. Quy trình theo Stage
Đọc `SKILL.md`, `policy/CURRENT_POLICY.md`, playbook theo `references/STAGE_INDEX.md`. Bảy Agent chỉ quy định vai trò; chi tiết kỹ thuật nằm trong các tài liệu tham chiếu.

```bash
python scripts/skillctl.py --project PROJECT status
python scripts/skillctl.py --project PROJECT context --stage 1 --inventory PROJECT/evidence/peripheral.json
python scripts/skillctl.py --project PROJECT preflight --stage 2
python scripts/skillctl.py --project PROJECT context --stage 3 --inventory PROJECT/evidence/peripheral.json --group GROUP_ID
```
`--group` chỉ lấy nhóm từ Stage 2 đã xác minh chữ ký; không loại bỏ các hard constraints hoặc khóa nhóm khác. Context gồm chính sách, playbook, ID rule, checklist giao tiếp theo schema và trạng thái workflow, không thay thế datasheet hay nội dung rule đầy đủ. `preflight` chỉ kiểm tra điều kiện vào Stage, không phê duyệt.

## 4. Vòng đời IF rules và ledger
Lớp `rule_engine/policy_v37/peripheral_lifecycle.json` giữ 136 rule ID, nguyên văn requirement và quy định Stage. Stage 1 có toàn bộ rule với phase VERIFY (xác minh phần schematic) hoặc PLAN (ngân sách kỹ thuật cho kiểm tra sau). Stage 2–4 chỉ yêu cầu rule thuộc giai đoạn phù hợp; Stage 5 yêu cầu đủ các rule của tất cả interface đã khai báo và mọi giới hạn. 321 rule nền, 25 CF và mọi gate native không bị giảm. `PLAN` không phải kết luận kỹ thuật đạt. Evidence đo thực tế bổ sung trong artifact từng Stage, không sửa peripheral.json đã khóa; nếu yêu cầu thiết kế/intent thay đổi phải phê duyệt lại.

```bash
python scripts/skillctl.py --project PROJECT ledger --stage 2 --inventory PROJECT/evidence/peripheral.json -o PROJECT/review/ledger2.json
python scripts/engineering_gate.py template --v37 --stage 2 --design PROJECT/board.kicad_pcb --peripheral-project PROJECT/evidence/peripheral.json -o PROJECT/evidence/draft2.json
```
Dùng `decisions` từ ledger draft phù hợp với template, bổ sung bằng chứng thật, rationale, reviewer. Tuân thủ các trường kế thừa V3.4/V3.5, thiết kế snapshot và inventory coverage. Mọi file thành viên nằm cạnh bundle, tên tương đối POSIX. Không tự ACCEPTED hoặc N/A. `engineering_gate.py seal DRAFT -o BUNDLE`; `engineering_gate.py verify BUNDLE --stage N --design DESIGN`; `workflow.py --project PROJECT record N engineering_gate BUNDLE`. Record mọi evidence bắt buộc khác. Dừng tại cổng ký người dùng.

Tại Stage 5, `skillctl.py ... ledger --stage 5 --inventory ... --carry-stage1` tạo **bản nháp** tham chiếu 12 ID schematic tĩnh được phép kế thừa, chỉ khi Stage 1 đã ký, tree/intent/policy/validator/origin bất biến. Đưa rows vào draft; Stage 5 vẫn cần toàn bộ 457 tiêu chí theo phạm vi và reviewer ký. Không kế thừa tự động dữ liệu vật lý, thông số dynamic, N/A hoặc constraints; kiểm tra lại các nguồn bên ngoài, phiên bản thiết bị và điều kiện vận hành. Nếu không chắc chắn, tạo quyết định mới. `engineering_gate.py verify` độc lập không thể xác thực origin khi có carry-forward, do đó sẽ chặn; dùng `workflow.py record` trên dự án đúng để kiểm tra chữ ký Stage 1, sau đó reviewer ký và `workflow.py check 5`. Không sao chép thủ công chữ ký.

`skillctl.py plan/repair --inventory FILE` chỉ là sàng lọc impact conservative: nếu Stage 1 hoặc intent thay đổi thì đánh giá lại từ Stage 1; nếu không, vẫn cần review vật lý từ Stage 2. Chưa có graph phụ thuộc chi tiết theo mọi net, nguồn ngoài hay toolchain. `skillctl.py verify --stage N` gọi workflow check; `release --output DIR` gọi pcba_release ở chế độ dry-run, chỉ thêm `--execute` khi được phép và đủ phê duyệt.

## 5. Headless-first và nghiệm thu native
```bash
python scripts/skillctl.py --project PROJECT inspect PROJECT/board.kicad_pcb
python scripts/quality.py PROJECT/board.kicad_pcb -o metrics.json
python scripts/extract_board.py PROJECT/board.kicad_pcb --backend headless -o inventory.json
python scripts/native_smoke_v37.py PROJECT/board.kicad_pcb -o smoke.json
python scripts/native_smoke_v37.py PROJECT/board.kicad_pcb --compare-native -o comparison.json
```
Board Model parse một lần mỗi lần đọc, giữ track/arc/via UUID, lớp đồng, footprint, pad (cả không net), outline raw và source SHA. Chiều dài cung qua start/mid/end. Backside transform, custom pad, zone connectivity, padstack phức tạp và courtyard chính xác chưa được chứng minh; status READ_PARTIAL hoặc UNKNOWN tương ứng; `READ_VALIDATED` chỉ là kiểm kê dữ liệu hỗ trợ. Không sử dụng schema headless làm router input. `extract_board.py` mặc định vẫn native để giữ hợp đồng candidate cũ; `quality.py` mặc định headless, `--backend native` so sánh khi cần. Native SWIG worker vẫn cần cho courtyard và ghi candidate. Smoke kiểm tra headless độc lập với native CLI DRC, kết quả DRC có lỗi vẫn có thể là NATIVE_CHECK_EXECUTED; không phải PASS. `--compare-native` thực hiện so sánh metrics với V3.6.2 native và giữ kết quả courtyard/routing geometry riêng.

Compiler KiCad 10 đã mở cho candidate; báo cáo RC4 xác nhận 26/26 fixture trên 10.0.8. Chạy `python scripts/native_release_v37.py` để nghiệm thu lại bản Stable và kiểm tra native DRC thực tế. Chưa có adapter IPC hoạt động.

## 6. Review, sửa và giới hạn
REVIEW chỉ đọc, báo cáo ở ngoài project hoặc thư mục review/evidence mới; `skillctl review BOARD` là kiểm kê headless, không tự thực hiện toàn bộ 457 kiểm tra. Đọc playbook DESIGN_REVIEW để chạy review đầy đủ. REPAIR dùng ECO có phạm vi duyệt, bảo vệ baseline và kiểm tra lại; `skillctl repair` không tự sửa PCB. Không thêm router nhiều lớp, fanout, Freerouting hay quyền import via. Những phần này dành cho V3.8. KiCad 10, Windows/macOS, ba board thật và hiệu quả token thực tế cần nghiệm thu độc lập. Tài liệu V3.6.x lịch sử chỉ tham khảo, không dùng để vượt chính sách V3.7.

## 8. Lịch sử bổ sung RC2
Đọc `references/V37_RC2_COMPLETION.md` để sử dụng full ledger, mapping evidence, dependency hash, so sánh ECO, review tổng hợp và native qualification. RC1 V3.7 phải được xác minh bằng bộ RC1 gốc trước khi reset trên bản sao bằng `workflow.py reapprove-v37`; không sao chép chữ ký cũ. V3.6 không bị buộc migration. Tại thời điểm RC2, compiler KiCad 10 còn bị chặn; V3.7.0 sử dụng chính sách mới ở phần cuối.


## RC3 — Tinh chỉnh vận hành
RC3 giữ nguyên policy và validator stamp của RC2. Không reset approval chỉ vì nâng cấp; xác minh trạng thái và evidence hiện tại. Compiler KiCad 10 và hình học headless chưa xác minh vẫn bị giới hạn như RC2.

## Lịch sử Native Qualification RC4 — 26 ca nghiệm thu

RC4 đã bổ sung 14 fixture nâng cao vào 12 fixture sàn chế tạo của RC2. Không thay đổi catalog, schema, validator hoặc mở khóa compiler KiCad 10. Dùng Python Core trong venv, chạy lệnh sau với KiCad 10 đã cài thật:

```powershell
.\.venv\Scripts\python.exe scripts\native_release_v37.py --kicad-cli "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" -o review\native-v37.json
```

Thay đường dẫn CLI bằng đường dẫn cài đặt thực tế. Runner tự tạo đủ 26 fixture trong thư mục tạm, chạy native DRC và giữ báo cáo, mã băm, phiên bản CLI, cùng loại và tên rule. `READY_FOR_HUMAN_NATIVE_REVIEW` chỉ cho biết các control phù hợp và cần kỹ sư xem xét; `NOT_TESTED` hoặc `BLOCKED` không cho phép phát hành. Không có cờ mở khóa tự động. Không chạy lại phê duyệt chỉ vì nâng cấp RC3→RC4 nếu kiểm tra chữ ký/evidence hiện có vẫn đạt. Xem `references/V37_NATIVE_QUALIFICATION.md` để kiểm tra ngữ nghĩa và phạm vi nghiệm thu.

## V3.7.0 — sử dụng hiện hành
Đọc `references/V37_STABLE_RELEASE.md` trước khi nâng cấp. `kicad_major: 10` sinh candidate chưa xác minh; bắt buộc native DRC và phê duyệt dự án. Validator SHA-256 thay đổi, không dùng chữ ký RC2/RC3/RC4 như phê duyệt Stable.
