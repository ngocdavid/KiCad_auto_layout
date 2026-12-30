# KiCad Auto Layout V3.10.0 — Hướng Dẫn Sử Dụng & Vận Hành Kỹ Thuật (Tiếng Việt)

> **Phiên bản:** V3.10.0 (giữ nguyên `policy_sha256` & `validator_sha256` từ V3.9.0 / RC4)  
> **EDA hỗ trợ:** KiCad 8, KiCad 9, KiCad 10 (CLI native + `pcbnew`) và KiCad 9/10/11 IPC API (`kipy`)  
> **AI Agent hỗ trợ:** Antigravity, Claude Code và OpenAI Codex (CLI / App)  
> **Bản Tiếng Anh:** [`USER_GUIDE_V3.10_EN.md`](./USER_GUIDE_V3.10_EN.md) · **Bộ Prompt Mẫu V3.10.0:** [`PROMPTS_V3.10_VI.md`](./PROMPTS_V3.10_VI.md)

---

## 1. KiCad Auto Layout V3.10.0 là gì?

**KiCad Auto Layout** là bộ công cụ **quản trị kỹ thuật fail-closed, kiểm định tự động và chuẩn hóa quy trình thiết kế mạch in (PCB)** dành cho AI Agent làm việc trên hệ thống nhúng (MCU/SoC, STM32, Zynq, mạch hỗn hợp, tốc độ cao và nhiều lớp).

Thay vì để AI tự do sửa file `.kicad_pcb` / `.kicad_sch` theo kiểu "đoán tọa độ", V3.10.0 thiết lập 5 lớp bảo vệ bắt buộc:

1. **457 tiêu chí kỹ thuật & 25 nhóm xung đột:** Bao phủ nguyên lý/pinmux, PDN, stackup, trở kháng/đường hồi tiếp (return path), EMC, DFM/DFA/DFT và các giao tiếp ngoại vi (`DDR`, `USB`, `Ethernet`, `PCIe`, `CAN`, `SPI/I2C/UART`, `RF`, `ADC/DAC`, `PoE`,...).
2. **5 cổng phê duyệt ký số Ed25519 ngoài Agent:** Mọi bước chuyển từ Stage 1 (Nguyên lý) đến Stage 5 (Xuất gói PCBA) đều phải do kỹ sư ký xác nhận ở terminal ngoài qua `scripts/workflow.py`. AI chỉ phân tích, xuất bản nháp, render và kiểm toán — **tuyệt đối không tự ký**.
3. **Review đa phương thức native trên KiCad 10:** `skillctl visual-review` tự động xuất ảnh render 3D raytrace (Top / Bottom / Isometric) và SVG 2D các lớp đồng/silkscreen/courtyard/schematic kèm bảng băm SHA-256, tự dọn file rác `.kicad_prl`.
4. **Cầu nối KiCad 9/10/11 IPC (`kipy`) & Kiểm toán MCP:** Sẵn sàng cho KiCad 11 (khi SWIG `pcbnew` bị loại bỏ), cho phép đọc trạng thái board đang mở (phát hiện chưa lưu trong GUI) và kiểm toán bắt buộc mọi thao tác sửa mạch từ MCP server bên ngoài (`skillctl ipc audit-mcp-edit`).
5. **Cô lập Autorouter ngoài & Tiếp nhận Hardware-as-Code:** Hỗ trợ **Freerouting 2.x** (binary native không cần Java hoặc file JAR có ghim SHA-256), kiểm toán cô lập cho **OrthoRoute / DeepPCB / Quilter**, và quy trình tiếp nhận mạch viết bằng code từ **atopile / tscircuit** vào kiểm soát Stage 1–5.

---

## 2. Yêu cầu hệ thống & Cài đặt đa nền tảng

### 2.1 Yêu cầu phần mềm
- **Python:** 3.10, 3.12 hoặc 3.13 (chạy tốt trên Linux, macOS, Windows)
- **KiCad:** KiCad 8, 9 hoặc 10 cài đặt trên máy local có `kicad-cli` trong `PATH` (khuyến nghị KiCad 10.0.8+ để dùng đủ `pcb render`, Design Variants `--variant` và `.kicad_jobset`)
- **Tùy chọn cho KiCad 9/10/11 Live IPC:** `pip install kicad-python` (bật `Preferences → Plugins → Enable KiCad API` trong cửa sổ KiCad)

### 2.2 Khởi tạo môi trường & Kiểm tra sức khỏe
Chạy từ thư mục gốc của repo Skill (`/ABS/SKILL`):

```bash
python3 scripts/bootstrap.py
python3 scripts/skillctl.py doctor
python3 -m unittest discover -s tests -q
```

Sau khi bootstrap, luôn dùng Python trong `.venv` (`.venv/bin/python` trên Linux/macOS hoặc `.venv\Scripts\python.exe` trên Windows) và **đường dẫn tuyệt đối** tới script khi thao tác trên dự án PCB bên ngoài.

### 2.3 Cài đặt cho Antigravity, Claude Code và OpenAI Codex

| Nền tảng Agent | File cấu hình / Thư mục nhận diện | Cách cài đặt |
|---|---|---|
| **Antigravity** | `plugin.json`, `rules/AGENTS.md`, `skills/kicad-auto-layout/SKILL.md` | Cài/bật trực tiếp repo dưới dạng Antigravity Plugin. |
| **Claude Code** | `.claude-plugin/plugin.json`, `~/.claude/skills/kicad-auto-layout`, `CLAUDE.md` | `python3 scripts/skillctl.py install-skill --target claude` (gọi bằng `/kicad-auto-layout`) |
| **OpenAI Codex** | `~/.agents/skills/kicad-auto-layout`, `.agents/skills/kicad-auto-layout`, `AGENTS.md` | `python3 scripts/skillctl.py install-skill --target codex` |

**Lệnh cài đặt 1 chạm cho cả Claude Code và Codex:**

```bash
# 1. Xem trước đường dẫn cài đặt (không ghi file)
python3 scripts/skillctl.py install-skill --target all --dry-run

# 2. Cài toàn máy bằng symlink (tự động chuyển sang copy sạch nếu OS chặn symlink)
python3 scripts/skillctl.py install-skill --target all

# 3. Hoặc cài riêng cho một dự án PCB cụ thể (.claude/skills & .agents/skills trong dự án)
python3 scripts/skillctl.py install-skill --target all --scope project --project-dir /ABS/PCB_PROJECT

# 4. In sẵn đoạn luật quản trị thường trực để dán vào CLAUDE.md hoặc AGENTS.md của dự án PCB
python3 scripts/skillctl.py install-skill --print-rules

# 5. Gỡ cài đặt an toàn (chỉ xóa symlink/bản copy do trình cài đặt tạo ra)
python3 scripts/skillctl.py install-skill --target all --uninstall
```

### 2.4 Biến môi trường khuyến nghị (tại terminal tin cậy)

```bash
export PCB_AGENT_REQUIRE_V37=1                       # Bắt buộc schema 5 giai đoạn V3.7+
export PCB_AGENT_PUBLIC_KEY_FILE=/ABS/keys/pub.pem   # Khóa công khai Ed25519 (KHÔNG đưa khóa riêng vào agent)
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3       # Python có pcbnew bindings (khi dùng worker native)
```

---

## 3. Các chế độ làm việc & Quy trình thiết kế 5 giai đoạn

Luôn làm việc trên **bản sao dự phòng** của dự án KiCad. Không bao giờ xuất file báo cáo vào `.pcb-agent-evidence/` hoặc `release/` (hãy dùng thư mục `review/` hoặc thư mục ngoài dự án).

| Chế độ | Mục đích | Lệnh khởi đầu |
|---|---|---|
| **DESIGN** | Thiết kế mạch mới / nâng cấp qua 5 Stage | `skillctl --project PROJECT init --v37` → `context --stage N` |
| **REVIEW** | Kiểm tra chỉ đọc, tuyệt đối không sửa file mạch | `skillctl --project PROJECT review BOARD --native-drc` |
| **REPAIR** | Sửa lỗi theo phạm vi ECO đã được kỹ sư duyệt | `skillctl --project PROJECT repair --inventory INV` |
| **MCP BRIDGE** | Kiểm toán các thao tác sửa trực tiếp từ MCP ngoài | `skillctl --project PROJECT ipc audit-mcp-edit ...` |
| **QUARANTINE** | Thử nghiệm định tuyến V3.8+ hoặc autorouter ngoài | `skillctl layout <subcommand> ...` |

### Tóm tắt 5 giai đoạn quản trị (Stage 1 → Stage 5)

1. **Khởi tạo & Kiểm tra trạng thái:**
   ```bash
   python3 scripts/skillctl.py --project /ABS/PROJECT init --v37
   python3 scripts/skillctl.py --project /ABS/PROJECT status
   python3 scripts/skillctl.py --project /ABS/PROJECT preflight --stage 1
   ```
   *(Lưu ý: chạy `init` không có `--v37` sẽ giữ schema V3.6 cho các dự án cũ.)*

2. **Stage 1 — Nguyên lý, Kiểm kê ngoại vi & ERC native (`playbooks/STAGE_01_SCHEMATIC.md`):**
   - Nạp ngữ cảnh & tiêu chí: `skillctl --project /ABS/PROJECT context --stage 1 --include-rules`
   - Xuất XML netlist native (`scripts/native_netlist_export.py`), đối chiếu chính xác MPN/package/pinmux theo datasheet, chạy `scripts/native_check.py --kind ERC` và `scripts/bom_audit.py`.
   - Lập ledger Stage 1 (`skillctl --project /ABS/PROJECT ledger --stage 1 --inventory INV --full`), ghi evidence và **dừng chờ kỹ sư ký Ed25519 Stage 1**.

3. **Stage 2 — Bố trí linh kiện, Stackup, Hành lang & Kế hoạch đi dây (`playbooks/STAGE_02_PLACEMENT.md`):**
   - Kiểm tra điều kiện đầu vào (`preflight --stage 2`), kiểm tra footprint/courtyard/cơ khí, chốt stackup, phân nhóm chức năng, quy tắc độ rộng/via và hành lang đi dây.
   - Chạy **Visual Review #1** (`skillctl visual-review ... --iso`) để soi trực quan hướng connector, dấu chân 1, chồng lấn silkscreen và va chạm 3D.
   - Ghi kế hoạch/evidence Stage 2 và **dừng chờ kỹ sư ký Ed25519 Stage 2**.

4. **Stage 3 — Đi dây từng nhóm & Khóa đồng (`playbooks/STAGE_03_ROUTING.md`):**
   - Nạp ngữ cảnh theo nhóm đã duyệt (`skillctl --project /ABS/PROJECT context --stage 3 --group GROUP_ID`).
   - Đi dây theo từng nhóm, bảo toàn dây/via đã khóa và đúng bảng độ rộng/via. Nếu dùng MCP ngoài hoặc autorouter ngoài, bắt buộc chạy `ipc audit-mcp-edit` hoặc `layout audit-external`.
   - Chạy DRC native + kiểm tra khớp nguyên lý (`scripts/native_check.py --kind DRC`), snapshot/khóa từng nhóm và **dừng chờ ký Ed25519 Stage 3**.

5. **Stage 4 — Tối ưu hóa, Return Path & DRC sạch 0 lỗi (`playbooks/STAGE_04_OPTIMIZATION.md`):**
   - So sánh trước/sau (`skillctl compare BEFORE AFTER`) để bảo đảm không xâm phạm nhóm đã khóa.
   - Kiểm tra lại đường hồi tiếp (return path), PDN, quỹ thời gian/SI-PI, chạy **Visual Review #2** (`skillctl visual-review ... --iso`) và đạt **native DRC tuyệt đối 0 lỗi / 0 dây chưa nối**.
   - **Dừng chờ ký Ed25519 Stage 4**.

6. **Stage 5 — Xuất gói sản xuất PCBA có kiểm soát (`playbooks/STAGE_05_RELEASE.md`):**
   - Xác minh đủ chữ ký Stage 1–4 và khớp chính xác SHA-256 board Stage 4.
   - Nếu kế thừa quyết định nguyên lý từ Stage 1 (`skillctl ledger --stage 5 --inventory INV --carry-stage1`), mọi file nguồn liên quan phải giữ nguyên hash như lúc ký Stage 1.
   - Chạy `skillctl release` (Mục 8), lưu toàn bộ mã băm gói xuất và **dừng chờ kỹ sư ký phát hành cuối cùng (Stage 5)**.

---

## 4. Review trực quan đa phương thức trên KiCad 10 (`visual-review`)

Lệnh `skillctl visual-review` xuất ảnh 3D raytrace và SVG 2D để cả AI đa phương thức (Antigravity / Claude Code / Codex) lẫn kỹ sư nhìn thấy trực tiếp board thật — không làm biến đổi file `.kicad_pcb` và tự động xóa file phụ `.kicad_prl` do KiCad 10 tạo ra.

```bash
# Xem trước danh sách lệnh kicad-cli (chưa ghi file)
python3 scripts/skillctl.py --project /ABS/PROJECT visual-review /ABS/PROJECT/board.kicad_pcb \
  --out-dir /ABS/PROJECT/review/visual \
  --schematic /ABS/PROJECT/board.kicad_sch \
  --iso --dry-run

# Chạy xuất trọn bộ 3D (Top, Bottom, Isometric) + 2D SVG đồng/silk/courtyard + SVG nguyên lý
python3 scripts/skillctl.py --project /ABS/PROJECT visual-review /ABS/PROJECT/board.kicad_pcb \
  --out-dir /ABS/PROJECT/review/visual \
  --schematic /ABS/PROJECT/board.kicad_sch \
  --variant DEFAULT \
  --quality high \
  --iso
```

**Kết quả trong `--out-dir` (bắt buộc là thư mục mới/rỗng nằm trong `review/` hoặc ngoài dự án):**
- `pcb_top_3d.png`, `pcb_bottom_3d.png` và `pcb_iso_3d.png` (khi bật `--iso`).
- `pcb_front_2d.svg`, `pcb_back_2d.svg` và thư mục `schematic/*.svg` (khi truyền `--schematic`).
- `visual_review.json` ghi rõ SHA-256 từng file, phiên bản `kicad-cli`, `source_unchanged: true` và `approval: false`.

> **Lưu ý:** Trạng thái `VISUAL_ARTIFACTS_READY_REVIEW_REQUIRED` chỉ xác nhận ảnh đã sẵn sàng để soi — **không bao giờ thay thế cho native ERC/DRC hay chữ ký người dùng**.

---

## 5. Cầu nối KiCad 9/10/11 IPC (`kipy`) & Kiểm toán MCP bên ngoài

KiCad 11 sẽ loại bỏ SWIG `pcbnew`. V3.10.0 bổ sung lớp đọc trực tiếp qua **KiCad IPC API (`kipy`)** và cổng kiểm toán bắt buộc cho mọi MCP server bên ngoài (`Konnect-EDA`, `kicad-mcp-kipy`,...).

### 5.1 Kiểm tra & Đọc trạng thái phiên KiCad đang mở
```bash
# Kiểm tra thư viện kipy và socket KiCad IPC
python3 scripts/skillctl.py ipc probe

# Đọc thông tin board đang mở (chỉ đọc) & kiểm tra bộ đệm GUI chưa lưu
python3 scripts/skillctl.py --project /ABS/PROJECT ipc inspect \
  --board /ABS/PROJECT/board.kicad_pcb \
  -o /ABS/PROJECT/review/ipc-snapshot.json
```
Luôn kiểm tra `unsaved_changes_suspected: false` (nhấn lưu trong KiCad trước) rồi mới kiểm toán file trên đĩa. Ngoài ra có thể dùng `--backend ipc` với `scripts/quality.py` và `scripts/extract_board.py`.

### 5.2 Kiểm toán bắt buộc sau khi MCP ngoài sửa mạch
Thực hiện đúng 6 bước trong [`playbooks/MCP_EXECUTION_BRIDGE.md`](../playbooks/MCP_EXECUTION_BRIDGE.md):
1. Sao lưu/chốt `review/baseline.kicad_pcb` trước khi cho MCP chỉnh sửa.
2. Cho MCP thực hiện đúng phạm vi được phép, rồi lưu file trong KiCad.
3. Chạy lệnh kiểm toán fail-closed:
   ```bash
   python3 scripts/skillctl.py --project /ABS/PROJECT ipc audit-mcp-edit \
     --baseline /ABS/PROJECT/review/baseline.kicad_pcb \
     --after /ABS/PROJECT/board.kicad_pcb \
     --scope /ABS/PROJECT/review/allowed_scope.json \
     --native-drc \
     --visual-dir /ABS/PROJECT/review/visual_after \
     -o /ABS/PROJECT/review/mcp-audit.json
   ```

| Trạng thái kiểm toán | Ý nghĩa & Hành động bắt buộc |
|---|---|
| `BLOCKED_LOCKED_CHANGE` | MCP làm thay đổi đồng đã khóa hoặc hình học bảo vệ → khôi phục hoặc xin duyệt phạm vi mới. |
| `BLOCKED_SCOPE` | MCP thêm dây/via ngoài `allowed_nets` / `allowed_layers` → hoàn tác hoặc điều chỉnh phạm vi. |
| `BLOCKED_NATIVE_DRC` | `kicad-cli pcb drc` còn lỗi hoặc net chưa nối → sửa sạch trước khi đi tiếp. |
| `MCP_EDIT_SCREEN_REVIEW_REQUIRED` | Đạt màn kiểm tra tự động (`approval: false`); kỹ sư soi ảnh render + JSON rồi ký duyệt. |

---

## 6. Định tuyến cô lập V3.8+ & External Autorouters

Toàn bộ kết quả định tuyến thử nghiệm (bộ giải V3.8+ nội bộ hoặc autorouter bên ngoài) đều mang tính **tùy chọn và cách ly vĩnh viễn** (`REJECTED_CANDIDATE.txt`), không bao giờ tự đẩy vào board production.

### 6.1 Bộ giải đa lớp nội bộ (`skillctl layout ...`)
```bash
# Chạy thử trên mẫu chuẩn & tối ưu 4 thứ tự đi dây
python3 scripts/skillctl.py layout plan examples/layout_v38_demo/reviewed_model.json -o /tmp/v38-plan.json
python3 scripts/skillctl.py layout optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o /tmp/v38-opt.json
python3 scripts/skillctl.py layout quality examples/layout_v38_demo/reviewed_model.json /tmp/v38-opt.json -o /tmp/v38-qual.json

# Thử nghiệm phạm vi có ký duyệt trên board thật (chỉ GENERAL_GPIO 2 chân LOW_SPEED)
python3 scripts/skillctl.py layout geometry /ABS/PROJECT/board.kicad_pcb -o /tmp/native.json
python3 scripts/skillctl.py layout review-template /tmp/native.json -o /tmp/review.json
# (Kỹ sư rà soát và điền đầy đủ /tmp/review.json)
python3 scripts/skillctl.py layout prepare /tmp/native.json /tmp/review.json -o /tmp/model.json
python3 scripts/skillctl.py layout signed-plan /ABS/PROJECT GROUP_ID /tmp/model.json -o /tmp/cand.json
python3 scripts/skillctl.py layout signed-verify /ABS/PROJECT GROUP_ID /tmp/model.json /tmp/cand.json -o /tmp/verify.json
python3 scripts/skillctl.py layout signed-stage /ABS/PROJECT GROUP_ID /tmp/model.json /tmp/cand.json /ABS/QUARANTINE_COPY -o /tmp/stage-dry.json
```
*(Thêm `--execute --kicad-cli /usr/bin/kicad-cli` để ghi sang thư mục cách ly. Xem chi tiết prefix receipt, `fanout`, `auto-fanout`, `tree`/`native-tree` tại [`HUONG_DAN_V3.8_VI.md`](./HUONG_DAN_V3.8_VI.md) và [`V38_STABLE_GUIDE.md`](./V38_STABLE_GUIDE.md).)*

### 6.2 Autorouter ngoài (Freerouting 2.x · OrthoRoute · DeepPCB · Quilter)
Xem quy trình chi tiết tại [`playbooks/EXTERNAL_AUTOROUTERS.md`](../playbooks/EXTERNAL_AUTOROUTERS.md):

```bash
# Chạy Freerouting 2.x (file binary native không cần Java hoặc JAR cũ) có kiểm tra SHA-256
python3 scripts/skillctl.py layout freerouting \
  /ABS/work/design.dsn /ABS/tools/freerouting EXPECTED_SHA256 /ABS/work/out.ses \
  --max-passes 50 -o /ABS/work/freerouting-report.json

# Kiểm toán cô lập bắt buộc sau khi import SES hoặc lưu board từ OrthoRoute / DeepPCB / Quilter
python3 scripts/skillctl.py layout audit-external \
  /ABS/PROJECT/review/baseline.kicad_pcb \
  /ABS/QUARANTINE/routed.kicad_pcb \
  /ABS/PROJECT/review/allowed_scope.json \
  --engine orthoroute \
  --native-drc \
  --visual-dir /ABS/PROJECT/review/visual_routed \
  -o /ABS/PROJECT/review/external-audit.json
```
Các giá trị `--engine` hỗ trợ: `freerouting`, `orthoroute`, `deeppcb`, `quilter`, `external`.

---

## 7. Tích hợp Hardware-as-Code (`atopile` / `tscircuit`)

Kỹ sư hoặc AI Agent có thể viết khối mạch bằng code trong **atopile** (`.ato`) hoặc **tscircuit** (`.tsx`), xuất sang KiCad rồi đưa vào kiểm soát 5 giai đoạn ([`playbooks/HARDWARE_AS_CODE_BRIDGE.md`](../playbooks/HARDWARE_AS_CODE_BRIDGE.md)):

1. Biên dịch & xuất `.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, thư viện và BOM vào một thư mục `PROJECT/` sạch.
2. Chạy `skillctl --project PROJECT init --v37`, sau đó thực hiện đầy đủ kiểm định Stage 1: xuất XML netlist native, đối chiếu chân IC theo datasheet gốc, chạy ERC native và `scripts/bom_audit.py`.
3. Lưu Git commit SHA và hash phụ thuộc của mã nguồn `.ato` / `.tsx` qua `skillctl dependencies`.
4. **Khóa nguồn chân lý sau Stage 1:** Sau khi kỹ sư đã ký Stage 1, tuyệt đối không chạy lại `ato build` / `tsci build` ghi đè âm thầm vào `PROJECT/` — mọi thay đổi nguyên lý/netlist đều phải đi qua quy trình ECO (`DESIGN_REPAIR.md`) và ký duyệt lại từ Stage 1.

---

## 8. Xuất gói sản xuất PCBA Stage 5, Design Variants, Jobsets & Kiểm toán BOM

### 8.1 Kiểm toán BOM độc lập (DNP, Variant & Trùng Reference)
```bash
python3 scripts/bom_audit.py /ABS/PROJECT/release/bom.csv --variant PROD_EU -o /ABS/PROJECT/review/bom-audit.json
```
Tự động phát hiện thiếu MPN/footprint ở linh kiện gắn mạch, tách riêng linh kiện DNP (thêm `--require-dnp-mpn` nếu muốn bắt buộc MPN cả với DNP), bắt lỗi trùng tên ký hiệu linh kiện (`R1` lặp lại) và nhận diện cột mã nhà cung cấp (`LCSC`, `DigiKey`, `Mouser`,...).

### 8.2 Xuất gói PCBA có kiểm soát (`skillctl release`)
```bash
# Chạy dry-run xem trước toàn bộ lệnh xuất gói
python3 scripts/skillctl.py --project /ABS/PROJECT release \
  --output /ABS/PROJECT/release/revA \
  --variant PROD_EU \
  --with-renders

# Chạy thật kèm Design Variant KiCad 10 và ảnh 3D đối chiếu
python3 scripts/skillctl.py --project /ABS/PROJECT release \
  --output /ABS/PROJECT/release/revA \
  --variant PROD_EU \
  --with-renders \
  --execute

# Hoặc xuất bằng tệp KiCad 10 .kicad_jobset (vẫn chạy bắt buộc ERC & DRC trước khi xuất)
python3 scripts/skillctl.py --project /ABS/PROJECT release \
  --output /ABS/PROJECT/release/revA_jobset \
  --jobset /ABS/PROJECT/production.kicad_jobset \
  --jobset-output fab \
  --execute
```
Stage 5 kiểm tra khớp chính xác SHA-256 board Stage 4, ép chạy ERC + DRC trước khi xuất Gerber, Drill, BOM, Pick-and-Place, STEP, PDF và ảnh render, sau đó dừng chờ kỹ sư ký duyệt phát hành cuối cùng.

---

## 9. Ký số Ed25519 ngoài Agent & Bảng xử lý sự cố nhanh

### Nguyên tắc ký số an toàn
Kỹ sư tạo và lưu khóa riêng Ed25519 hoàn toàn bên ngoài workspace của AI Agent, tự rà soát evidence từng giai đoạn và chạy `scripts/workflow.py --project /ABS/PROJECT approve <STAGE>` tại terminal tin cậy. Chi tiết xem [`APPROVAL_AND_EVIDENCE.md`](./APPROVAL_AND_EVIDENCE.md).

### Bảng xử lý các trạng thái & lỗi thường gặp

| Hiện tượng / Trạng thái | Nguyên nhân | Cách xử lý an toàn |
|---|---|---|
| `KIPY_NOT_INSTALLED` | Chưa cài `kicad-python` trong Python đang chạy | Cài `pip install kicad-python` (tùy chọn; các lệnh CLI offline vẫn chạy bình thường). |
| `IPC_UNAVAILABLE` | KiCad chưa mở hoặc chưa bật KiCad API | Mở KiCad 9/10/11 và bật `Preferences → Plugins → Enable KiCad API`. |
| `unsaved_changes_suspected: true` | Board đã sửa trong giao diện KiCad nhưng chưa bấm lưu | Nhấn `Ctrl+S` trong KiCad, sau đó chạy lại `skillctl ipc inspect` trước khi audit. |
| `BLOCKED_NATIVE_DRC` | `kicad-cli pcb drc` còn vi phạm hoặc dây chưa nối | Xem báo cáo JSON DRC, khắc phục trên mạch và chạy kiểm toán lại. |
| `BLOCKED_LOCKED_CHANGE` / `BLOCKED_SCOPE` | MCP hoặc autorouter đụng vào đồng khóa / ngoài phạm vi | Hoàn tác thay đổi sai phạm vi hoặc xin duyệt ECO bổ sung. |
| `NOT_TESTED` khi chạy `visual-review` | Không tìm thấy `kicad-cli` trong `PATH` | Cài KiCad 10 hoặc truyền `--kicad-cli /ABS/PATH/TO/kicad-cli`. |
| `Unsafe report path` / `Output aliases input` | Đường dẫn xuất đè file gốc hoặc ghi vào `.pcb-agent-evidence/` / `release/` | Xuất sang tệp/thư mục mới bên trong `review/` hoặc bên ngoài thư mục dự án. |
| Lệch validator ở dự án V3.6 / RC cũ | Dự án đã ký ở phiên bản trước | Xác minh bằng đúng bộ công cụ gốc trước; chỉ migrate trên bản sao khi kỹ sư đồng ý (`LEGACY_SCHEMAS.md`). |
