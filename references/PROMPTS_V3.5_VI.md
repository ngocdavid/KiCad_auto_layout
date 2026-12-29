> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

# BỘ 9 PROMPT SỬ DỤNG KICAD AUTO LAYOUT SKILL V3.5

**Phạm vi:** 5 prompt thực hiện Stage 1–5 và 4 prompt review độc lập sau Stage 1–4. Dùng trong Codex/AI Agent với Skill `kicad-auto-layout` đã cài.

**Quy ước chung:** AI phải đọc `SKILL.md` và `references/STAGE_INDEX.md`, chỉ nạp tài liệu của stage cần làm; thao tác trên **bản sao dự án**, không tự ký `approve`, không sửa quy tắc đã phê duyệt. Kết quả phải phân biệt **đã thực thi**, **đề xuất** và **chưa kiểm chứng**. KiCad ERC/DRC và người review vẫn là các cửa kiểm soát bắt buộc. Với dự án có sẵn, xác minh và hoàn thiện evidence của stage trước thay vì thiết kế lại.

**Quy trình đề xuất:** Thực hiện Stage N → Review Stage N → sửa nếu cần → Agent ghi evidence bằng `workflow.py record` → người duyệt ký `approve N` → kiểm tra chữ ký bằng `workflow.py check` → Stage N+1. Stage 5 là giai đoạn phát hành, chỉ ký sau khi xác nhận gói PCBA.


## Yêu cầu V3.5 bắt buộc cho cả 9 Prompt

Đọc `references/ROUTING_STRATEGY_V35_GUIDE.md`. Áp dụng đủ 321 ID (285 cũ + 36 RS) và 25 nhóm CF. Không chọn rule thấp hơn để bỏ qua yêu cầu điện, DFM hoặc phạm vi ECO. Stage 1 export native XML và classification đúng pin/topology, class membership; Stage 2 xây dựng plan, constraints, width/via style, assigned layers, corridor, dependency, thứ tự waves và khóa bằng signed gate. Dùng `routing_strategy.py resolve ... --style ...` và `plan ... --plan ...` trước ký Stage 2; không route khi xung đột hoặc cycle. Stage 3 chỉ route theo nhóm và lịch đã duyệt; P/N xử lý chung, DDR theo byte lane, không generic router với critical net; chạy RQ/native/engineering checks và lưu snapshot/lock IDs mỗi nhóm. Stage 4 so sánh trước/sau, bảo vệ ECO, không giảm chất lượng điện để đẹp hơn. Stage 5 ledger đủ 321 ID và 25 CF, tất cả group status khớp PCB. Dùng `engineering_gate.py template --v35`, seal/verify/record evidence thật. Không tự ký. Nếu cần đổi plan/style/constraints phải quay lại Stage 2; đổi classification quay lại Stage 1. Nếu chỉ review mạch cũ không migrate. `PCB_AGENT_REQUIRE_V35=1` trong môi trường quản trị đáng tin cậy.

### Yêu cầu kỹ thuật kế thừa V3.4

Đọc `references/ENGINEERING_V34_GUIDE.md`, `knowledge_base/physics_fundamentals/README.md` và EA catalog theo Stage. Giữ nguyên 52 + 140 + 44 + 49 EA tiêu chí V3.4; bổ sung 36 RS, không áp dụng số liệu tham khảo chưa xác minh. Dự án mới `workflow.py init` tạo schema V3.5; mạch cũ review-only không cần migrate. Nếu được người dùng cho phép áp dụng quy trình ký mới trên bản sao, chạy `upgrade-v35` để lưu manifest cũ và mở lại Stage cho review/reapproval; không reset bằng tay. Với V3.5 mỗi Stage bổ sung `engineering_gate` bằng `template --v35`, evidence thật, quyết định người review, seal/verify và record; Agent không tự ký. Thiếu bằng chứng hoặc FAIL/UNKNOWN ở phép kiểm tra đã khai báo phải được giải quyết trước khi ký. Stage 2 khóa profile width/via theo Net Class/Layer; Stage 3–5 kiểm định lại RQ bằng mã nguồn, ECO routing-only có baseline/scope, không đổi profile nếu chưa duyệt lại Stage 2. Native báo cáo phải gắn input SHA, source-tree và project-rule hashes; Stage 4 strict DRC PASS; Stage 5 gắn PCB Stage 4 và manifest/ZIP. Các phép tính RLC, delay, BGA, via/plane/stitching là phép đo/sàng lọc, không phải kết luận SI/PI/EMC.

## 01 — THỰC HIỆN STAGE 1 — SCHEMATIC & LINH KIỆN

> Sử dụng skill `kicad-auto-layout` V3.5 để thực hiện **Stage 1** cho dự án KiCad hiện tại. Đọc đúng hướng dẫn Stage 1, phân tích yêu cầu mạch nhúng ARM MCU/SoC, chọn linh kiện theo datasheet, hoàn thiện schematic (nguồn, decoupling, clock, reset, boot, debug, pinmux và giao tiếp). Kiểm tra ERC, pinmux, power budget, BOM/MPN và chạy schematic audit bằng công cụ thật.
> Xuất `.kicad_sch`, BOM và đầy đủ báo cáo/evidence Stage 1; nêu lỗi chưa xử lý và thông tin chưa xác minh. Không tự thay đổi yêu cầu, không tạo thông số linh kiện giả và **dừng để review**, chưa `approve`.

## R1 — REVIEW SAU STAGE 1 — SCHEMATIC

> Sử dụng skill `kicad-auto-layout` V3.5 để **review độc lập kết quả Stage 1**, ở chế độ chỉ đọc. Kiểm tra ERC, netlist, nguồn, clock, reset, boot, SWD/JTAG, pinmux, decoupling, giao tiếp, BOM/MPN và phù hợp datasheet đúng mã MCU/SoC. Xác minh báo cáo gắn với đúng schematic, phân loại lỗi Critical/Major/Minor; chỉ rõ sheet, reference/net, bằng chứng và cách khắc phục.
> Xuất báo cáo PASS/REWORK/UNKNOWN có căn cứ; không chỉnh sửa file, không ghi nhận thay người thiết kế và không ký duyệt. Nếu đạt, đề nghị người có thẩm quyền duyệt Stage 1.

## 02 — THỰC HIỆN STAGE 2 — FOOTPRINT, CƠ KHÍ & PLACEMENT

> Sử dụng skill `kicad-auto-layout` V3.5 để **thực hiện Stage 2** sau khi xác minh Stage 1 đã được phê duyệt. Kiểm tra/gán hoặc tạo footprint theo datasheet (pad, pin 1, courtyard, silkscreen, 3D nếu có); xác định outline, lỗ gá, connector, keepout và ràng buộc cơ khí. Phân nhóm nguồn, MCU, decoupling, clock, memory, analog, giao tiếp; ưu tiên quan hệ điện và đường dòng điện trước thẩm mỹ.
> Tạo nhiều placement candidate khi khả thi; dùng Placement Optimizer và Expert Rule Engine để đánh giá courtyard, HPWL, congestion, orientation và alignment. Áp dụng phương án được kiểm chứng lên **bản sao** `.kicad_pcb`, chạy DRC phù hợp với board chưa routing, xuất placement report/evidence Stage 2 và **dừng để review**, chưa routing.

## R2 — REVIEW SAU STAGE 2 — FOOTPRINT & PLACEMENT

> Sử dụng skill `kicad-auto-layout` V3.5 và `layout_expert_agent.md` để **review độc lập Stage 2**, không sửa PCB. Kiểm tra đối chiếu pin/footprint với datasheet, pin 1, courtyard, vị trí connector/lỗ gá/keepout, các linh kiện khóa; phân nhóm chức năng và đánh giá tụ decoupling, crystal, DC/DC, ESD, ADC/VREF, ratsnest, HPWL và khả năng thoát dây.
> Nêu rõ reference, tọa độ, rule ID, phép đo/bằng chứng, rủi ro EMI và phương án di chuyển/xoay. Phân biệt phép đo PASS với điều cần REVIEW/UNKNOWN. Xuất báo cáo PASS/REWORK/UNKNOWN và đề nghị duyệt Stage 2 khi đạt; không tự ký.

## 03 — THỰC HIỆN STAGE 3 — PCB ROUTING

> Sử dụng skill `kicad-auto-layout` V3.5 để **thực hiện Stage 3**, chỉ khi Stage 1–2 đã được phê duyệt. Đọc netlist, geometry, stackup, `.kicad_pro/.kicad_dru`; phân loại net theo yêu cầu điện, EMI, nguồn, clock và giao tiếp. Chạy `electrical_review.py`, bảo vệ các net critical hoặc chưa có ràng buộc xác thực; không tự route RF/DDR/differential/controlled impedance bằng router tổng quát.
> Routing các net đủ điều kiện bằng engine của Skill/Freerouting nếu sẵn có; ưu tiên 45°, đường ngắn hợp lý, ít via, fanout và return path tốt. Chỉ áp dụng candidate hợp lệ vào **bản sao**, chạy native DRC với baseline phù hợp board chưa hoàn chỉnh, báo cáo unconnected và protected nets. Xuất `.kicad_pcb` cùng routing/electrical/DRC evidence; **dừng để review**.

## R3 — REVIEW SAU STAGE 3 — ROUTING

> Sử dụng skill `kicad-auto-layout` V3.5 để **review độc lập PCB đã routing ở Stage 3**. Kiểm tra schematic–PCB parity, DRC và delta từ baseline, unrouted/protected nets, clearance, width, via, stackup, return path/GND, fanout, nguồn xung, clock, USB/CAN/SDMMC/RF và các vùng có nguy cơ EMI. Dùng Expert Rules để tìm zigzag, detour và via không cần thiết.
> Xuất danh sách lỗi Critical/Major/Minor kèm net, lớp, vị trí, bằng chứng và hướng sửa; tách rõ lỗi vật lý xác nhận với cảnh báo cần chuyên gia/SI-PI. Không sửa board hoặc tự ký. Chỉ đề nghị duyệt Stage 3 khi đáp ứng các điều kiện gate được quy định.

## 04 — THỰC HIỆN STAGE 4 — TỐI ƯU LAYOUT

> Sử dụng skill `kicad-auto-layout` V3.5 để **thực hiện Stage 4** sau khi Stage 3 đã duyệt. Đo baseline routing (DRC/unrouted, chiều dài, via, bend, detour, congestion); chạy Expert Rule Engine, thử các phương án cải thiện placement cục bộ/reroute trên **các bản sao** mà công cụ thực sự hỗ trợ. Giảm đường vòng, zigzag và via, tối ưu đường hồi dòng, fanout và tuyến nguồn/clock mà không vi phạm điện, EMI, cơ khí hoặc net được bảo vệ.
> So sánh trước/sau bằng metric và KiCad DRC; rollback nếu xuất hiện vi phạm mới. Nêu rõ nội dung đã sửa, nội dung chỉ đề xuất và mục cần kiểm tra thủ công. Xuất PCB candidate tối ưu, comparison report, return-path review và evidence Stage 4; **dừng để review**, không tự approve.

## R4 — REVIEW SAU STAGE 4 — LAYOUT TỐI ƯU

> Sử dụng skill `kicad-auto-layout` V3.5 và Layout Expert Agent để **review độc lập kết quả Stage 4** ở chế độ chỉ đọc. So sánh PCB trước/sau: DRC, unconnected, parity, chiều dài trace, số via, bend, detour, fanout, polygon GND, return path, nhiễu từ DC/DC, thiết kế clock và khoảng cách linh kiện.
> Không chấp nhận phương án chỉ đẹp hơn nhưng kém an toàn điện hoặc phát sinh lỗi DRC. Xác định PASS/REWORK/UNKNOWN, mọi rule chưa có bằng chứng và những thay đổi cần rollback, kèm báo cáo trước/sau. Nếu đạt, đề nghị người duyệt ký Stage 4; không sửa hoặc tự ký.

## 05 — THỰC HIỆN STAGE 5 — KIỂM TRA & XUẤT PCBA

> Sử dụng skill `kicad-auto-layout` V3.5 để **thực hiện Stage 5** sau khi Stage 1–4 đã có phê duyệt hợp lệ. Chạy ERC/DRC, schematic–PCB parity, kiểm tra unrouted, stackup, silkscreen, pin 1, cực tính, BOM/MPN, DNP, footprint, pick-and-place và các điều kiện DFM/DFA; xác minh với hồ sơ nhà sản xuất khi có.
> Dùng công cụ release để xuất Gerber, Drill, BOM, Pick & Place, assembly/fabrication drawings và STEP khi hỗ trợ; đóng gói fab/assembly ZIP, manifest SHA-256 và báo cáo release vào `release/`. Chỉ ghi evidence Stage 5 khi file hợp lệ; báo cáo mọi mục thiếu, không ghi RELEASED nếu còn lỗi quan trọng. **Dừng để người phụ trách ký phê duyệt Stage 5**, không tự approve.


## Nhắc dùng workflow (không thay thế công việc thiết kế)

```bash
export SKILL=/absolute/path/to/.agents/skills/kicad-auto-layout
export PROJECT=/absolute/path/to/project-copy
export PCB_AGENT_PUBLIC_KEY_FILE=/secure/approval-public.pem
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" status
# Agent tạo evidence thật rồi record từng kind theo STAGE_INDEX/REPORT_SCHEMAS:
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" record 2 board "$PROJECT/board.kicad_pcb"
# Sau khi có đầy đủ các evidence thường và bundle đã review/verify:
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" record 2 engineering_gate "$PROJECT/review_v35/stage2/bundle/gate.json"
# Người duyệt ký trong terminal riêng, khóa riêng nằm ngoài quyền Agent:
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" approve 2 --reviewer "PCB Reviewer" --note "Placement accepted" --private-key /secure/approval-private.pem
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" check 2
```

**Lưu ý:** `workflow.py` chỉ quản lý evidence/gate; không có lệnh `run stage` để tự thiết kế. Rule chuyên gia V3.3 hỗ trợ đánh giá và so sánh, **không tự thay thế** công cụ tạo SCH, DRC của KiCad hoặc bộ autorouter đầy đủ. Với hạng mục thiếu khả năng tự động, Agent phải báo trạng thái chưa hoàn tất, không tự kết luận PASS.

## Yêu cầu Multilayer kế thừa từ V3.2 (áp dụng cho cả 9 prompt V3.3)
Đọc `references/MULTILAYER_V32.md` và tạo checklist đúng Stage bằng `multilayer_review.py`. Xác minh các rule áp dụng, nguồn datasheet, stackup, nhà máy, bằng chứng và trạng thái UNKNOWN. Stage 1 phân loại net theo chức năng chân; Stage 2 xác nhận stackup, Stage 2/3 sinh candidate DRC trong thư mục riêng từ profile đã review, không ghi đè rule ký duyệt; Stage 3/4 chạy native DRC và kiểm tra dương/âm các rule; Stage 5 kiểm tra lại release manifest V3.1 và báo cáo impedance khi áp dụng. Không coi compiler là kiểm tra SI/PI hoặc cổng ký duyệt. Không tự ký hoặc nới rule để đạt điểm. Các bước review phải độc lập.

## Yêu cầu Routing Quality V3.3 áp dụng cho cả 9 prompt

Đọc `references/PROFESSIONAL_ROUTING_GUIDE.md`, `ROUTING_QUALITY_STANDARD.md`, `routing_quality/catalog.json` (44 rule RQ-01..44). Stage 1 xác định nhóm net/bus/differential. Stage 2 tạo inventory và profile đã được người thiết kế xác minh; không lấy bề rộng phổ biến làm chuẩn tự động. Stage 3 dùng bội số 45°, không bẻ trực tiếp 90°, kích thước dây/via đúng profile, chỉ neck-down có lý do kỹ thuật. Chạy `routing_quality_check.py audit BOARD --profile PROFILE -o REPORT --gate` sau mỗi nhóm routing. Stage 4 so sánh cùng profile, giữ nguyên đối tượng ngoài ECO; Stage 5 chạy lại audit trên đúng board đã duyệt Stage 4. Nếu gate bị BLOCKED, loại candidate và khắc phục; REVIEW/UNKNOWN phải xác minh phù hợp với rule. Không coi kết quả đo hình học là DRC/SI/PI. Không tự ký duyệt, không giảm chất lượng điện để đẹp hơn, không hạ rule để đạt gate.

## L — REVIEW & SỬA ROUTING MẠCH V3.1/V3.2 CÓ SẴN

> Sử dụng `kicad-auto-layout` V3.5. Đọc `PROFESSIONAL_ROUTING_GUIDE.md`, `ROUTING_QUALITY_STANDARD.md`, `LEGACY_ROUTING_REPAIR.md`. Giữ nguyên dự án gốc, workflow, chữ ký và release cũ. Tạo bản sao baseline, chạy native DRC và `routing_quality_check.py inventory`, sau đó xây dựng profile chiều rộng theo Net Class/Layer, Via Palette, bus corridors, source/datasheet/stackup thực tế; đề nghị người thiết kế duyệt profile. Chạy audit --gate cho baseline, phân loại 44 rule theo FAIL/REVIEW/UNKNOWN/MEASURED_PASS và tiêu chí cần review thủ công. Tạo ECO plan, phạm vi net/layer/vùng/UUID được phép sửa và ràng buộc bảo vệ; trình duyệt phạm vi. Sau khi được phép, chỉ chỉnh routing cục bộ trên candidate riêng, không reroute toàn bộ, không sửa schematic/placement/stackup/rules đã duyệt trong chế độ routing-only. Tuân thủ width cố định, H/V/45°, không góc 90° trực tiếp, via đúng palette, bus đồng nhất. Chạy `compare BASELINE CANDIDATE --profile PROFILE --scope SCOPE -o REPORT --gate`, chạy audit và native DRC/parity trên candidate, review return path và các rule thủ công. Không chấp nhận BLOCKED, không xóa baseline, không tự tạo ngoại lệ hoặc tự ký. Giữ toàn bộ report before/after, diff, hash và các quyết định review. Xác định Stage cần duyệt lại theo artifact/evidence thực tế; chỉ phát hành khi toàn bộ gate và người duyệt đã xác nhận.

## Bổ sung yêu cầu kỹ thuật kế thừa theo Stage

| Prompt | Kiểm định V3.4 kế thừa |
|---|---|
| 01 / R1 | `native_netlist_export.py`, exact pin assertions, PDN rail, ERC source tree, USB-C/DDR/CAN theo datasheet; không suy luận bằng tên/đếm linh kiện. |
| 02 / R2 | physical stackup, BGA metadata, decoupling rail/return pins, profile width/via và lớp đồng đã review; dùng model chỉ khi đủ dữ liệu ở placement. |
| 03 / R3 | 44 RQ, `engineering_pipeline.py` + native DRC, per-endpoint timing, via/return/filled copper, edge và SI/PI/EMC review. |
| 04 / R4 | ECO before/after, cùng profile đã khóa, no-regression, strict DRC PASS, các check kỹ thuật không còn FAIL/UNKNOWN. |
| 05 | release native, kiểm tra profile, toàn bộ evidence, PCB Stage 4, SHA và ZIP manifest; không force bypass. |

Đối với Prompt L, giữ nguyên bản gốc và review trước, chỉ upgrade-v35 nếu được phép; sau review lập ECO, sửa Stage sớm nhất cần thay đổi, bổ sung native provenance và signed engineering evidence nếu đã migrate.

## L2 — REVIEW CHIẾN LƯỢC ROUTING CỦA MẠCH CŨ

> Sử dụng Skill V3.5 trên bản sao, không đổi trạng thái ký. Kiểm kê 321 rule, 25 CF; tạo classification, width/via style, constraints và routing plan candidate từ dữ liệu thực. Phân loại vấn đề do rule xung đột, bố trí chưa khả thi, thiếu corridor, routing nhóm rời rạc, vi phạm hình học hoặc dữ liệu chưa đủ. Đề xuất sửa theo ECO từng nhóm, không rip-up toàn bộ. Chạy resolve, plan, corridors và RQ audit; lưu baseline, phạm vi được sửa và snapshot. Khi được duyệt, sửa từ Stage sớm nhất bị ảnh hưởng, giữ lock và kiểm tra regression. Chỉ upgrade-v35 khi người dùng cho phép. Không tự ký, không khẳng định SI/PI/EMC khi chưa xác minh.
