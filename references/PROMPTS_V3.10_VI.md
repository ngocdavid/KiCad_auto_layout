# KiCad Auto Layout V3.10.0 — Bộ 25 Prompt Mẫu Chuẩn (Tiếng Việt)

> **Dùng được cho:** Antigravity, Claude Code (`/kicad-auto-layout`) và OpenAI Codex  
> **Tài liệu hướng dẫn:** [`HUONG_DAN_V3.10_VI.md`](./HUONG_DAN_V3.10_VI.md) · **Bản Tiếng Anh:** [`PROMPTS_V3.10_EN.md`](./PROMPTS_V3.10_EN.md)

## Hướng dẫn sử dụng nhanh

1. Thay thế các biến trong ngoặc nhọn như `<PROJECT_DIR>`, `<BOARD_FILE>`, `<SCHEMATIC_FILE>`, `<GROUP_ID>`, `<VARIANT>`, `<SCOPE_JSON>` bằng đường dẫn tuyệt đối thực tế (luôn thao tác trên **bản sao dự phòng**).
2. Trên **Claude Code**, bạn có thể thêm `/kicad-auto-layout` ở đầu prompt. Trên **Antigravity** và **OpenAI Codex**, chỉ cần dán trực tiếp sau khi đã cài Skill.
3. Mọi prompt đều tuân thủ quy tắc fail-closed: đọc `policy/CURRENT_POLICY.md`, chạy `scripts/skillctl.py` bằng đường dẫn tuyệt đối, lưu báo cáo ngoài `.pcb-agent-evidence/` và `release/`, và **dừng trước bước kỹ sư ký Ed25519 ở ngoài Agent**.

---

## Nhóm A — Khởi tạo & Kiểm tra môi trường

### P01 — Kiểm tra môi trường & Khởi tạo dự án (`--v37`)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0. Đọc `policy/CURRENT_POLICY.md` trước.
Chạy `skillctl doctor`, `skillctl ipc probe` và `skillctl --project <PROJECT_DIR> status`.
Nếu `<PROJECT_DIR>` chưa được khởi tạo, hãy xác nhận với tôi việc dùng schema `--v37` (hay `--v36` cho dự án cũ) trước khi chạy `init`. Tuyệt đối không tự migrate hay tự ký.
Báo cáo năng lực `kicad-cli` (drc_json, bom_variant, pcb_render, pcb_svg, jobset_run), tình trạng `kipy` IPC, trạng thái workflow hiện tại và các hạng mục chưa xác minh.
```

### P02 — Tiếp tục dự án đang làm & Kiểm tra điều kiện đầu vào (Preflight)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 trên `<PROJECT_DIR>`.
Đọc `policy/CURRENT_POLICY.md`, chạy `skillctl --project <PROJECT_DIR> status` và `skillctl --project <PROJECT_DIR> preflight --stage <STAGE_N>`.
Nạp playbook hiện hành bằng `skillctl --project <PROJECT_DIR> context --stage <STAGE_N>` rồi tóm tắt các Stage đã duyệt, danh sách evidence còn thiếu và mọi điểm chặn (blocker) trước khi ký duyệt. Không sửa file mạch hay nguyên lý.
```

---

## Nhóm B — Quy trình thiết kế quản trị 5 giai đoạn (`DESIGN`)

### D01 — Stage 1: Nguyên lý, Kiểm kê ngoại vi, Pinmux, Nguồn & ERC native
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ DESIGN (Stage 1) trên bản sao `<PROJECT_DIR>`.
Đọc `policy/CURRENT_POLICY.md`, `playbooks/STAGE_01_SCHEMATIC.md` và nạp tiêu chí bằng `skillctl --project <PROJECT_DIR> context --stage 1 --include-rules`.
Thực hiện kiểm kê đầy đủ ngoại vi, đối chiếu chính xác MPN/package/revision theo datasheet gốc, xuất XML netlist native, kiểm tra pinmux/miền điện áp/ngân sách nguồn, chạy ERC native bằng `kicad-cli` và kiểm toán BOM bằng `scripts/bom_audit.py`.
Lập ledger Stage 1 (`skillctl ledger --stage 1 --inventory <INVENTORY_JSON> --full`), lưu bản nháp evidence vào `review/`, và DỪNG trước bước kỹ sư ký Ed25519 Stage 1. Báo cáo rõ lỗi phát hiện và phần chưa xác minh.
```

### D02 — Stage 2: Bố trí linh kiện, Stackup, Hành lang, Kế hoạch đi dây & Visual Review #1
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ DESIGN (Stage 2) trên `<PROJECT_DIR>`.
Xác minh Stage 1 đã ký (`preflight --stage 2`), nạp `playbooks/STAGE_02_PLACEMENT.md` và `skillctl context --stage 2 --include-rules`.
Kiểm tra footprint native, courtyard, vùng cấm cơ khí, stackup, phân nhóm chức năng, bảng độ rộng/via, hành lang dự phòng và ràng buộc giao tiếp.
Chạy `skillctl --project <PROJECT_DIR> visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_s2 --iso`, trực tiếp xem toàn bộ ảnh 3D PNG và 2D SVG để soi va chạm cơ khí/silkscreen/hướng connector, lập ledger Stage 2 và DỪNG trước bước ký Ed25519 Stage 2.
```

### D03 — Stage 3: Đi dây từng nhóm, Khóa đồng & DRC native
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ DESIGN (Stage 3) trên `<PROJECT_DIR>` cho nhóm đã phê duyệt `<GROUP_ID>`.
Xác minh chữ ký Stage 1–2 và nạp ngữ cảnh nhóm bằng `skillctl --project <PROJECT_DIR> context --stage 3 --group <GROUP_ID>`.
Không dùng headless inventory làm đầu vào định tuyến. Bảo toàn toàn bộ dây/via đã khóa và các nhóm đi trước, tuân thủ bảng độ rộng/via và hành lang đã duyệt, kiểm tra bằng DRC native (`kicad-cli --schematic-parity`) và lập evidence snapshot/lock nhóm.
DỪNG trước bước ký Ed25519 Stage 3 và báo cáo đầy đủ vi phạm, ngoại lệ và ràng buộc chưa kiểm chứng.
```

### D04 — Stage 4: Tối ưu hóa, Return Path / SI-PI, Visual Review #2 & DRC sạch 0 lỗi
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ DESIGN (Stage 4) trên `<PROJECT_DIR>`.
Nạp `playbooks/STAGE_04_OPTIMIZATION.md` và `skillctl context --stage 4 --include-rules`.
Chỉ tối ưu trong phạm vi cho phép; chạy `skillctl compare <BEFORE_BOARD> <BOARD_FILE>` để xác nhận không chạm vào các nhóm đã khóa.
Kiểm tra lại đường hồi tiếp (return path), PDN, quỹ thời gian/SI-PI, chạy `skillctl visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_s4 --schematic <SCHEMATIC_FILE> --iso` và soi toàn bộ ảnh render, đồng thời đạt DRC native sạch tuyệt đối 0 lỗi / 0 dây chưa nối.
DỪNG trước bước ký Ed25519 Stage 4.
```

### D05 — Stage 5: Xuất gói PCBA có kiểm soát (Variants, Jobsets, BOM DNP & Ảnh 3D)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ DESIGN (Stage 5) trên `<PROJECT_DIR>`.
Xác minh đủ chữ ký Stage 1–4 và khớp chính xác SHA-256 board Stage 4 (`preflight --stage 5`).
Rà soát độ phủ đủ 457 tiêu chí, 25 nhóm xung đột và mọi ràng buộc ngoại vi; chỉ dùng `--carry-stage1` khi mã băm các file nguồn Stage 1 không hề thay đổi.
Chạy dry-run xem trước gói xuất (`skillctl --project <PROJECT_DIR> release --output <PROJECT_DIR>/release/<REV> --variant <VARIANT> --with-renders`), kiểm toán BOM DNP/MPN/trùng ký hiệu bằng `scripts/bom_audit.py`, và chỉ chạy `--execute` khi mọi cổng kiểm tra đều đạt.
Lưu toàn bộ mã băm gói xuất và DỪNG trước bước kỹ sư ký phát hành Stage 5.
```

---

## Nhóm C — Kiểm tra chỉ đọc & Review đa phương thức (`REVIEW`)

### R01 — Review trực quan đa phương thức (KiCad 10 3D Iso/Top/Bottom + 2D SVG)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ CHỈ ĐỌC trên `<BOARD_FILE>`.
Chạy `skillctl --project <PROJECT_DIR> visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_check --schematic <SCHEMATIC_FILE> --iso` (xác nhận `source_unchanged: true` và không còn file `.kicad_prl`).
Mở xem trực tiếp toàn bộ ảnh 3D PNG (Isometric, Top, Bottom) và 2D SVG. Đánh giá hướng connector, dấu chân 1, chồng lấn/khả năng đọc silkscreen, khoảng hở courtyard, lỗ bắt vít và nguy cơ va chạm cơ khí. Không sửa bất kỳ file nguồn nào và không coi ảnh render là kết quả DRC.
```

### R02 — Review chỉ đọc nguyên lý & ngoại vi
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ REVIEW chỉ đọc trên `<SCHEMATIC_FILE>` trong `<PROJECT_DIR>`.
Đọc `playbooks/DESIGN_REVIEW.md` và `playbooks/STAGE_01_SCHEMATIC.md`.
Kiểm kê ngoại vi, MPN chính xác, kết nối chân/net, miền điện áp, cây nguồn/tụ lọc, mạch reset/boot/debug, trạng thái DNP trong BOM và chạy ERC native qua `kicad-cli`.
Liệt kê từng finding kèm mã rule, mức độ nghiêm trọng, bằng chứng, tác động kỹ thuật và các mục cần đối chiếu lại datasheet. Không sửa file.
```

### R03 — Review chỉ đọc bố trí linh kiện, courtyard & cơ khí
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ REVIEW chỉ đọc trên `<BOARD_FILE>`.
Đánh giá footprint, courtyard, vùng cấm cơ khí, tản nhiệt, phân bổ stackup/hành lang, vị trí connector và khả năng thoát chân (fanout).
Chạy `skillctl visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_place --iso` và soi ảnh trực tiếp. Đánh dấu rõ mọi vùng hình học chưa được xác minh. Không sửa file.
```

### R04 — Review chỉ đọc đi dây & DRC native
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ REVIEW chỉ đọc trên `<BOARD_FILE>`.
Chạy `skillctl --project <PROJECT_DIR> review <BOARD_FILE> --native-drc` và `scripts/quality.py <BOARD_FILE> --backend headless`.
Đánh giá độ rộng mạch, góc đi dây, mật độ via, cặp vi sai, cân bằng độ dài, khoảng cách đồng–mép mạch và toàn bộ vi phạm/net hở từ DRC native. Phân biệt rõ màn sàng lọc headless với bằng chứng DRC native. Không sửa file.
```

### R05 — Review chỉ đọc PDN, SI/PI & Return Path
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ REVIEW chỉ đọc trên `<PROJECT_DIR>`.
Rà soát vị trí tụ lọc/via nguồn PDN, tính liên tục của mặt phẳng tham chiếu, điểm dây tín hiệu cắt khe mặt đất, đường hồi tiếp tốc độ cao, giả định trở kháng và ngân sách timing/skew theo từng giao tiếp.
Ghi rõ mọi giả định cần mô phỏng SPICE/trường điện từ hoặc đo thực tế — không đánh đồng màn kiểm tra quy tắc với chứng nhận SI/PI/EMC.
```

### R06 — Kiểm toán toàn bộ board & Đề xuất kế hoạch ECO
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ REVIEW chỉ đọc trên `<PROJECT_DIR>`.
Thực hiện kiểm toán tổng thể gồm nguyên lý/ERC, bố trí & ảnh 3D (`skillctl visual-review ... --iso`), đi dây & DRC native, PDN/SI-PI, BOM (`scripts/bom_audit.py`) và DFM/DFA/DFT.
Xuất báo cáo phân loại theo mức độ (Blocker / Major / Minor), độ phủ tiêu chí và đề xuất phạm vi ECO cụ thể; tuyệt đối không sửa file hay xác nhận sẵn sàng sản xuất.
```

---

## Nhóm D — Sửa lỗi có kiểm soát theo phạm vi ECO (`REPAIR`)

### F01 — Phân tích nguyên nhân gốc & Lập kế hoạch ECO (Dừng trước khi sửa)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ lập kế hoạch REPAIR trên `<PROJECT_DIR>`.
Đọc `playbooks/DESIGN_REPAIR.md`, phân tích lỗi `<MO_TA_LOI>`, xác định nguyên nhân gốc, các net/linh kiện/UUID bị ảnh hưởng, vùng đồng đã khóa và các Stage chịu tác động bằng `skillctl --project <PROJECT_DIR> repair --inventory <INVENTORY_JSON>`.
Xuất kế hoạch phạm vi ECO chặt chẽ (`allowed_nets`, `allowed_layers`, danh sách file được phép chạm) và DỪNG chờ tôi duyệt phạm vi trước khi sửa.
```

### F02 — Thực thi sửa mạch theo đúng phạm vi ECO đã duyệt
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 ở chế độ REPAIR trên bản sao `<PROJECT_DIR>`, giới hạn tuyệt đối trong phạm vi ECO đã duyệt `<SCOPE_JSON>`.
Chốt bản gốc `<PROJECT_DIR>/review/baseline.kicad_pcb` trước khi sửa. Chỉ thực hiện đúng phần sửa nguyên lý/bố trí/đi dây được cấp phép, không đụng nhóm đã khóa hay net ngoài phạm vi.
Không đi dây lại toàn board và không gỡ bỏ đánh dấu khóa/cô lập. Báo cáo chính xác những gì đã sửa để chuẩn bị kiểm tra sau sửa.
```

### F03 — Kiểm tra sau sửa, So sánh trước/sau & Kế hoạch ký duyệt lại
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 để kiểm định kết quả ECO trên `<PROJECT_DIR>`.
Chạy `skillctl --project <PROJECT_DIR> compare <BASELINE_BOARD> <BOARD_FILE>`, ERC/DRC native (`--schematic-parity`), `skillctl visual-review <BOARD_FILE> --out-dir <PROJECT_DIR>/review/visual_eco --iso`, đồng thời kiểm tra lại toàn bộ evidence và nhóm khóa bị ảnh hưởng.
Tổng hợp rõ không có lỗi hồi quy (hoặc các blocker còn lại) và liệt kê đúng những Stage cần kỹ sư ký Ed25519 lại. Không tự ký và không chạy `reapprove-v37` khi chưa có lệnh rõ ràng.
```

---

## Nhóm E — Các cầu nối mới của V3.10.0: KiCad IPC (`kipy`), MCP, Autorouter ngoài & HaC

### M01 — Kiểm tra phiên KiCad 9/10/11 đang mở qua IPC (`kipy`)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 để kiểm tra phiên KiCad đang mở cho `<BOARD_FILE>`.
Chạy `skillctl ipc probe` và `skillctl --project <PROJECT_DIR> ipc inspect --board <BOARD_FILE> -o <PROJECT_DIR>/review/ipc_live.json`.
Xác nhận board đang mở khớp đúng `<BOARD_FILE>` và kiểm tra `unsaved_changes_suspected`. Nếu phát hiện có thay đổi chưa lưu trong GUI, hãy dừng lại nhắc tôi nhấn lưu trong KiCad trước khi chạy DRC hay diff trên đĩa. Không dùng ảnh chụp IPC làm quyền đi dây.
```

### M02 — Sửa mạch qua MCP bên ngoài + Kiểm toán bắt buộc `ipc audit-mcp-edit`
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 theo `playbooks/MCP_EXECUTION_BRIDGE.md` trên bản sao `<PROJECT_DIR>`.
1. Xác nhận đã sao lưu `<PROJECT_DIR>/review/baseline.kicad_pcb` (và `ipc inspect` báo `unsaved_changes_suspected: false` nếu đang mở GUI KiCad).
2. Chỉ thực hiện đúng thao tác `<MO_TA_SUA_MACH>` thông qua KiCad MCP server trong phạm vi `<SCOPE_JSON>`, giữ nguyên mọi đối tượng đã khóa.
3. Sau khi lưu file xuống đĩa, chạy bắt buộc:
   `skillctl --project <PROJECT_DIR> ipc audit-mcp-edit --baseline <PROJECT_DIR>/review/baseline.kicad_pcb --after <BOARD_FILE> --scope <SCOPE_JSON> --native-drc --visual-dir <PROJECT_DIR>/review/visual_mcp -o <PROJECT_DIR>/review/mcp_audit.json`
4. Soi ảnh render và JSON kiểm toán. Dừng ngay nếu gặp `BLOCKED_LOCKED_CHANGE`, `BLOCKED_SCOPE` hoặc `BLOCKED_NATIVE_DRC`. Trạng thái `MCP_EDIT_SCREEN_REVIEW_REQUIRED` chỉ đạt màn sàng lọc (`approval: false`), chờ kỹ sư rà soát và ký duyệt.
```

### E01 — Định tuyến đa lớp cô lập V3.8+ có ký phạm vi & Tối ưu 4 thứ tự
```text
Sử dụng bộ công cụ định tuyến cô lập V3.8+ trong `kicad-auto-layout` V3.10.0 (`references/V38_STABLE_GUIDE.md`) trên `<PROJECT_DIR>` cho nhóm `GENERAL_GPIO` đã duyệt `<GROUP_ID>`.
Xác minh chữ ký Stage 1–2 và khóa công khai (`PCB_AGENT_PUBLIC_KEY_FILE`), trích xuất lại hình học native (`skillctl layout geometry`), chuẩn bị model từ bản review của kỹ sư, rồi chạy `skillctl layout signed-plan`, `signed-verify`, `signed-optimize --attempts 4` và `signed-quality`.
Nếu có nhóm đi trước, yêu cầu prefix receipt đã ký hợp lệ ngoài Agent — không tự ký. Nếu chạy `signed-stage`, chỉ ghi vào thư mục cách ly độc lập giữ nguyên `REJECTED_CANDIDATE.txt` và so sánh chỉ số chất lượng + DRC native với baseline.
```

### E02 — Xem trước thoát chân QFP/QFN & Cây đa chân (Cô lập)
```text
Sử dụng lệnh xem trước cô lập của `kicad-auto-layout` V3.10.0 (`skillctl layout auto-fanout` hoặc `skillctl layout native-tree`) trên model đã review `<MODEL_JSON>` và file yêu cầu `<REQUEST_JSON>`.
Báo cáo đầy đủ danh sách chân, các chân bị bỏ qua (`skipped_details`), nhánh không tìm được đường, chiều dài thoát chân, số via và giới hạn khoảng hở toàn stack.
Không import bản xem trước, không tự suy diễn fanout BGA/DDR/cặp vi sai và không tuyên bố hoàn thành định tuyến.
```

### E03 — Chạy Freerouting 2.x (Binary native / JAR) có ghim SHA-256 & Kiểm toán cô lập
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 theo `playbooks/EXTERNAL_AUTOROUTERS.md`.
Chạy Freerouting 2.x có xác thực mã băm SHA-256:
`skillctl layout freerouting <DESIGN_DSN> <FREEROUTING_PATH> <EXPECTED_SHA256> <OUT_SES> --max-passes 50 -o <WORK_DIR>/fr_report.json`
Xác nhận trạng thái `SES_PREVIEW_ONLY` (`import_allowed: false`). Sau khi import SES thủ công vào bản sao cô lập `<QUARANTINE_BOARD>`, chạy `skillctl layout audit-external <BASELINE_BOARD> <QUARANTINE_BOARD> <SCOPE_JSON> --engine freerouting --native-drc --visual-dir <WORK_DIR>/vis_fr -o <WORK_DIR>/fr_audit.json`, soi ảnh render và giữ nguyên `REJECTED_CANDIDATE.txt`.
```

### E04 — Kiểm toán cô lập kết quả Autorouter ngoài (`OrthoRoute` / `DeepPCB` / `Quilter`)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 theo `playbooks/EXTERNAL_AUTOROUTERS.md` để kiểm toán board `<QUARANTINE_BOARD>` do `<ENGINE: orthoroute|deeppcb|quilter>` đi dây.
Chạy lệnh:
`skillctl layout audit-external <BASELINE_BOARD> <QUARANTINE_BOARD> <SCOPE_JSON> --engine <ENGINE> --native-drc --visual-dir <PROJECT_DIR>/review/vis_ext -o <PROJECT_DIR>/review/ext_audit.json`
Soi trực tiếp ảnh 3D/2D được xuất và báo cáo đầy đủ: bảo toàn đối tượng cố định, diff đồng khóa, tuân thủ phạm vi net/layer, kết quả DRC native và các mục SI/PI/return path còn cần kiểm tra. Không tự đẩy kết quả cô lập sang board sản xuất.
```

### H01 — Tiếp nhận mạch Hardware-as-Code (`atopile` / `tscircuit`) vào Stage 1
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 theo `playbooks/HARDWARE_AS_CODE_BRIDGE.md` cho dự án KiCad vừa xuất từ `<HAC_TOOL: atopile|tscircuit>` vào `<PROJECT_DIR>`.
Coi mọi file biên dịch ra là đầu vào CHƯA XÁC MINH. Khởi tạo bằng `skillctl --project <PROJECT_DIR> init --v37`, xuất XML netlist native, đối chiếu chân IC và MPN với datasheet gốc, chạy ERC native bằng `kicad-cli` và kiểm toán BOM bằng `scripts/bom_audit.py`, đồng thời lưu Git commit SHA mã nguồn `.ato`/`.tsx` bằng `skillctl dependencies`.
DỪNG trước bước ký Ed25519 Stage 1 và lưu ý khóa nguồn chân lý (không chạy `ato build` / `tsci build` ghi đè sau khi đã ký Stage 1 nếu không mở ECO).
```

---

## Nhóm F — Nghiệm thu Toolchain & Kiểm toán BOM độc lập

### Q01 — Nghiệm thu Toolchain KiCad 10 cục bộ & Bộ test hồi quy
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 để nghiệm thu toolchain cục bộ trên máy này (không đụng tới dự án sản xuất).
Chạy `skillctl doctor`, `scripts/static_quality_v362.py`, trọn bộ unit test (`python -m unittest discover -s tests -q`) và (nếu đã cài KiCad 10 CLI) chạy `scripts/native_release_v37.py` xuất báo cáo vào thư mục review tạm mới.
Báo cáo phiên bản `kicad-cli`, các tính năng đã dò thấy, số lượng test đạt, lỗi tĩnh và phân biệt rõ test tổng hợp với nghiệm thu KiCad native. Không dùng kết quả này làm chứng nhận phê duyệt PCB.
```

### Q02 — Kiểm toán BOM độc lập (DNP, Design Variant & Trùng ký hiệu)
```text
Sử dụng Skill `kicad-auto-layout` V3.10.0 để kiểm toán tệp BOM `<BOM_CSV>` cho biến thể thiết kế `<VARIANT>`.
Chạy `python scripts/bom_audit.py <BOM_CSV> --variant <VARIANT> -o <PROJECT_DIR>/review/bom_audit.json`.
Báo cáo số dòng gắn mạch (populated) và số dòng DNP, các linh kiện thiếu MPN/footprint/giá trị, ký hiệu linh kiện bị trùng lặp, cột mã nhà cung cấp phát hiện được (`LCSC`/`DigiKey`/`Mouser`), và danh sách việc cần sửa trước khi xuất gói PCBA Stage 5.
```
