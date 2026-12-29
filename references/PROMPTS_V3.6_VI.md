> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

> V3.6.1: bộ hướng dẫn/prompt V3.6 kế thừa nguyên schema. Trước khi thực hiện, đọc `STABILITY_V361_GUIDE.md`, chạy `scripts/doctor.py`, và tuân thủ native worker, courtyard và quy trình phục hồi manifest mới.

# Bộ 15 prompt KiCad Auto Layout Skill V3.6

Dùng với Codex Agent, một Skill duy nhất `kicad-auto-layout`. Căn cứ: ZIP V3.6, SKILL.md, references/STAGE_INDEX.md, PERIPHERAL_V36_GUIDE.md, ROUTING_STRATEGY_V35_GUIDE.md, ENGINEERING_V34_GUIDE.md, LEGACY_ROUTING_REPAIR.md và scripts/workflow.py. Không sửa Skill để vượt gate.

## Cách sử dụng

- Dán Prompt 00 một lần khi bắt đầu phiên; sau đó dán một prompt tác vụ. Trong phiên mới, dán lại Prompt 00. Nếu Agent hỗ trợ lưu hướng dẫn dự án, có thể lưu phần 00 vào AGENTS.md sau khi người dùng đồng ý.
- Thay các trường `[PROJECT]`, `[SKILL]`, `[YÊU CẦU]`, `[PHẠM VI]` nếu cần; nếu chưa điền, Agent tìm trong workspace, không tự chọn khi nhiều dự án phù hợp.
- D01–D05: thiết kế mới hoặc tiếp tục thiết kế theo 5 stage. R01–R05: review chỉ đọc, có thể dùng riêng lẻ. F01–F04: lập kế hoạch và sửa lỗi theo phạm vi. R05 là review tổng thể trước sản xuất.
- Review không tự phê duyệt. Sửa thiết kế chỉ sau khi phạm vi được người dùng chấp thuận. Không tự chuyển stage.

## Prompt 00 — Khởi tạo phiên làm việc (dùng chung)

```text
Sử dụng Skill kicad-auto-layout V3.6 tại [SKILL] cho dự án [PROJECT]. Đọc SKILL.md, references/STAGE_INDEX.md, PERIPHERAL_V36_GUIDE.md, các guide V3.4/V3.5 và agent/reference phù hợp với tác vụ tiếp theo. Xác nhận phiên bản, root schematic, PCB, thư viện, file cấu hình, công cụ KiCad thực tế và trạng thái workflow. Dùng đường dẫn tuyệt đối cho script, kiểm tra --help trước khi chạy. Chỉ sửa trên bản sao dự án; giữ nguyên nguồn và evidence bất biến. Lưu baseline và SHA-256 của thiết kế, rules và source tree.
Áp dụng 321 tiêu chí kế thừa và 136 tiêu chí interface theo phạm vi liên quan, không áp dụng máy móc mọi rule cho mọi net. Kiểm tra đủ 25 nhóm xung đột theo gate. Nạp kiến thức theo giao tiếp thực tế. Nguồn thông số là datasheet, errata, hardware design guide, package pin table, chuẩn giao tiếp và stackup nhà sản xuất PCB; lưu mã tài liệu, revision, trang/mục, đường dẫn và hash khi có. Không dùng giá trị mẫu làm giới hạn thật.
Với dự án mới, init workflow V3.6; dự án cũ chỉ upgrade-v36 trên bản sao sau khi được cho phép (reset phê duyệt). Không tự migrate khi chỉ review. Yêu cầu môi trường tin cậy đặt PCB_AGENT_REQUIRE_V36=1 cho workflow V3.6; không hạ schema để vượt kiểm tra. Kiểm tra workflow status và check N --entry trước khi thực hiện stage N khi áp dụng.
Trong mọi tác vụ, báo rõ PASS theo phép đo cụ thể, FAIL/BLOCKER, UNKNOWN, REVIEW, REQUIRES_EXPERT_REVIEW; không đổi thiếu evidence thành PASS. Không tự nhận là người phê duyệt, không truy cập private key, không ký hoặc tạo reviewer giả. Không xem ERC/DRC hay hình học là bằng chứng SI/PI/EMC. Không tự ý thay đổi schematic, constraints, footprint, stackup, nhóm khóa hoặc evidence đã duyệt.
Với tác vụ thiết kế/sửa có stage gate: tạo bundle bằng engineering_gate.py template --v36 --stage N --design DESIGN --peripheral-project evidence/peripheral.json; điền đầy đủ evidence thật và quyết định đã được người có thẩm quyền review, seal, verify, record N engineering_gate; record thêm toàn bộ evidence thông thường. Nếu chưa có xác nhận, để draft và báo blocker, không giả lập ACCEPTED. Mọi đường dẫn evidence nằm trong project; member bundle tương đối với thư mục bundle. Stage 1 pin inventory; Stage 2 pin routing plan, constraints và style; thay đổi phải phê duyệt lại theo dependency. Không chạy approve thay người dùng. Kết thúc bằng danh sách file tạo/sửa, kết quả tool, rule ID, rủi ro, evidence còn thiếu và hướng dẫn người dùng phê duyệt nếu đủ điều kiện.
```

## A. Thiết kế theo 5 Stage

### D01 — Stage 1: Schematic và lựa chọn linh kiện

```text
Thực hiện riêng Stage 1 cho [PROJECT], yêu cầu [YÊU CẦU]. Đọc embedded_schematic_agent.md, ARM_EMBEDDED_SCHEMATIC_GUIDE.md, REPORT_SCHEMAS.md và guide V3.6. Lập kiến trúc khối, yêu cầu nguồn, môi trường, connector, giao tiếp, chế độ hoạt động và tiêu chí kiểm thử. Nếu yêu cầu chưa đủ, nêu giả định hoặc blocker trước khi chốt linh kiện.
Chọn part number/package chính xác, kiểm tra nguồn cung nếu có dữ liệu, footprint và linh kiện thay thế có điều kiện. Thiết kế schematic phân nhóm chức năng; kiểm tra nguồn, PDN, decoupling, reset, boot, oscillator, debug, protection, level shifting, isolation, trạng thái power-off và unused pins.
Kiểm kê tất cả peripheral MCU/MPU/SoC/FPGA và thiết bị ngoài, kể cả peripheral không dùng. Xác định variant, mode/rate, PHY, topology, role, bus width, pinmux, voltage domain, clock, DMA/remap/shared resources. Dùng native_netlist_export.py, embedded_schematic_audit.py, schematic_topology_audit.py, highspeed_classifier.py, peripheral.py review và peripheral_pinmux.py với bảng chân đúng package. Kiểm tra pin_nets theo native XML, nguồn tài liệu và phân loại net. Solver chỉ là ứng viên; kiểm tra tài nguyên chia sẻ riêng. Tính pull-up, timing, PDN, ADC, crystal bằng calculator khi phù hợp. Mọi giới hạn số có nguồn và đơn vị; mọi constraint net thuộc đúng interface.
Tạo evidence/peripheral.json và coverage rationale/evidence; phân loại toàn bộ net, bao gồm power/ground; chạy native ERC trên root schematic và kiểm tra toàn bộ sheet. Kiểm tra schematic audit, BOM, power budget và pinmux. Không để net thiếu kết nối hoặc lỗi ERC không được giải quyết. Chuẩn bị evidence loại schematic, bom, erc_report, component_review, schematic_audit, pinmux, power_budget và engineering_gate V3.6 theo schema thật. Dừng ở Stage 1; chỉ đề nghị người dùng ký nếu mọi điều kiện đã đạt. Không placement/routing.
```

### D02 — Stage 2: Footprint, cơ khí và placement

```text
Thực hiện riêng Stage 2. Xác minh Stage 1 đã được ký hợp lệ, source tree và peripheral inventory không đổi. Đọc functional_placement_agent.md, layout_expert_agent.md, FUNCTIONAL_PLACEMENT.md và guide routing strategy.
Kiểm tra footprint theo package drawing, pad number, pin 1, courtyard, polarity, chiều cao, assembly clearance, connector, mounting hole, board outline, keepout. Đồng bộ schematic–PCB và kiểm tra parity. Chọn stackup thực tế, reference planes, vùng cách ly, phân bố nhiệt và dòng nguồn; không tự sửa schematic để thuận tiện layout.
Placement theo khối chức năng và luồng tín hiệu: decoupling sát chân nguồn, crystal loop, PHY–connector–ESD–termination theo topology, RF keepout, analog/VREF, DDR byte lanes, BGA escape và đường clock. Dùng placement_courtyard.py, placement_geometry_export.py, expert_review.py/expert_rank.py, multilayer_review.py và kiểm tra cơ khí thực tế. Tạo ứng viên nếu cần; chọn theo hard checks trước thẩm mỹ.
Tạo style profile dự án (width đồng nhất theo class, via palette, layer, clearance, exception có nguồn), constraints.json và routing_plan.json. Bao phủ net từ native XML Stage 1; khai báo groups, layers, waves 1–7, dependencies, factors, corridor hoặc lý do N/A, timing_group và pair khi cần. Dùng routing_strategy.py resolve/plan/corridors; giao cắt constraints V3.6 với giới hạn net/layer/region và style. W0 dự trù nguồn/plane/corridor; không ép thứ tự khi topology đòi hỏi khác. Không sử dụng mặc định minh họa.
Chuẩn bị board, footprint_review, mechanical_review, placement_report và engineering_gate V3.6 cùng style, plan, constraints và ledger/evidence. Dừng trước routing; yêu cầu người dùng review/khóa Stage 2.
```

### D03 — Stage 3: PCB routing

```text
Thực hiện riêng Stage 3 sau khi xác minh Stage 1–2, inventory, plan, style và constraints đã khóa. Đọc routing_agent.md, ARM_ROUTING_RULES.md, PROFESSIONAL_ROUTING_GUIDE.md, ROUTING_QUALITY_STANDARD.md và guide V3.5/V3.6.
Kiểm tra stackup, .kicad_pro, .kicad_dru, actual net classes, plane/return path, approved corridor và constraint intersections trước khi route. Dùng constraint_compile.py/routing_width_compile.py trên ứng viên cô lập khi phù hợp; kiểm tra thủ công các giới hạn không biểu diễn được, không ghi đè rules âm thầm. Lập lịch theo routing_strategy.py plan, dependencies và waves đã duyệt: nguồn cục bộ/decoupling/escape; RF/clock/analog; DDR/MIPI/USB/PCIe/Ethernet; phân phối nguồn; bus điều khiển; GPIO; tuning/fill/verification, điều chỉnh theo plan đã ký.
Route từng group, không toàn board ngẫu nhiên. Giữ uniform width theo class, via palette, góc 45° thông thường, không góc 90° trực tiếp; ngoại lệ có căn cứ kỹ thuật và phê duyệt. Bảo vệ return path, differential coupling, length/delay/skew, topology, crosstalk, stubs, thermal và clearance. Xét package/via delay nếu giao tiếp yêu cầu. Không dùng generic router cho RF, DDR, BGA hoặc differential; adapter route.py chỉ cho nhóm GPIO single-layer đã duyệt, trên candidate. Nếu không có công cụ phù hợp, báo UNROUTABLE/BLOCKER, không tự giảm hard limits.
Sau mỗi nhóm chạy routing_quality_check.py audit --gate, native DRC và engineering checks phù hợp; lưu PCB snapshot, UUID lock_ids, rationale/evidence theo group_status.json. Không sửa nhóm đã khóa nếu chưa được phép. Khi hoàn tất, refill zones, kiểm tra toàn bộ kết nối, parity, DRC và electrical/geometry audit; không dùng baseline ngoại lệ để che lỗi cuối. So sánh đầy đủ 44 RQ rules, 49 EA liên quan, ledger và interface decisions. Chuẩn bị board, drc_report, routing_report, electrical_review, project_rules và engineering_gate V3.6. Dừng chờ ký Stage 3.
```

### D04 — Stage 4: Tối ưu và kiểm tra hồi quy

```text
Thực hiện riêng Stage 4. Xác minh Stage 3, lưu baseline PCB/rules/evidence bất biến. Đọc review_agent.md, NATIVE_GEOMETRY_AND_RIPUP.md, LEGACY_ROUTING_REPAIR.md, ENGINEERING_V34_GUIDE.md và guide V3.5/V3.6.
Đánh giá topology, đường dòng nguồn/return, decoupling, via transitions, plane splits, copper fill, thermal, EMI, delay/skew, impedance, routing uniformity và chất lượng hình học. Đưa ra danh sách vấn đề theo rule ID, ref/net/UUID, vị trí, số đo, risk và đề xuất. Xác định phạm vi tối ưu được người dùng cho phép; không thay đổi schematic, placement, stackup, approved rules hoặc locked groups ngoài phạm vi. Nếu cần, quay về stage sớm nhất chịu ảnh hưởng.
Tạo ứng viên tối ưu cục bộ; không hy sinh SI/PI, timing, DFM hoặc kết nối để giảm via/chiều dài hay làm đẹp. Dùng routing_quality_check.py audit/compare --gate, routing_compare.py, engineering_pipeline.py, routing_strategy.py locks/rank khi phù hợp. Với routing-only ECO dùng scope đã duyệt và cùng profile cho baseline/candidate. So sánh lỗi theo identity/fingerprint, không chỉ số lượng. Refill, kiểm tra strict native DRC, ERC/parity và toàn bộ interface; tạo group_status mới cho exact board. Loại ứng viên vi phạm hoặc suy giảm hard constraints; giữ baseline.
Chuẩn bị board, drc_report, comparison_report, return_path_review và engineering_gate V3.6. Báo số đo trước/sau, vấn đề tồn đọng, yêu cầu simulation/lab nếu cần. Dừng chờ phê duyệt Stage 4.
```

### D05 — Stage 5: Hồ sơ sản xuất PCBA

```text
Thực hiện riêng Stage 5 sau khi xác minh phê duyệt Stage 4. Dùng đúng PCB đã ký; không chỉnh sửa board để vượt kiểm tra. Đọc manufacturing_agent.md, REPORT_SCHEMAS.md, COMMAND_REFERENCE.md, APPROVAL_AND_EVIDENCE.md, guide V3.5/V3.6.
Chạy lại strict native ERC/DRC/parity, routing_quality_check.py audit --gate, engineering review và interface verification trên đúng phiên bản thiết kế. Kiểm tra đủ 321 ID kế thừa và 25 conflict dispositions, 136 family checklist theo instance áp dụng và mọi declared numeric bound; không đánh dấu N/A cho bound đã khai báo. Kiểm tra nguồn tài liệu, group snapshots/locks, pin inventory, style/plan và source hashes. Không sử dụng intermediate baseline exception.
Kiểm tra DFM/DFA theo nhà sản xuất: outline, stackup/impedance notes, drill, plating, solder mask, paste, fiducials, tooling, panel nếu yêu cầu, BOM MPN/DNP, polarity, centroid rotation, assembly side, connector và test points. Tạo Gerber, drill, fab/assembly ZIP, BOM, CPL/PnP, assembly drawings và hardware test plan theo capability thực tế bằng pcba_release.py và công cụ KiCad được hỗ trợ. Kiểm tra trực quan output, đơn vị, layer, hash, file ZIP và tất cả files_sha256 trong release_manifest.
Chuẩn bị release_manifest, fab_package, assembly_package và engineering_gate V3.6; record đầy đủ từ thư mục release nguyên vẹn, xác minh snapshot companion files. Nếu thiếu kiểm chứng bắt buộc, giữ trạng thái BLOCKED, không phát hành production-ready. Dừng chờ người dùng ký approve 5; chỉ báo release đã phê duyệt khi workflow xác minh chữ ký thật.
```

## B. Review độc lập (không sửa thiết kế)

### R01 — Review schematic và giao tiếp ngoại vi

```text
Review chỉ đọc schematic của [PROJECT], không sửa bất kỳ file thiết kế hoặc manifest nào. Kiểm tra đủ sheet, native ERC, netlist XML, exact MPN/package/pin mapping, power budget, reset/boot/debug/clock, decoupling, protection, voltage domains và trạng thái power-off. Đối chiếu từng interface với datasheet/errata/hardware guide, kiểm tra topology, role, variant/rate, PHY, pull-up/termination, timing, unused pins, mux/remap/DMA/clock/shared resource. Dùng native_netlist_export.py, embedded_schematic_audit.py, schematic_topology_audit.py, peripheral.py review, pinmux solver/checker và calculators phù hợp; không suy đoán dữ liệu chân. Kiểm tra inventory, pin_nets, coverage_evidence và ledger Stage 1 nếu có. Phân biệt lỗi ERC và lỗi điện/chức năng mà ERC không thấy. Xuất review/R01_schematic.md và findings JSON có ID, ref/pin/net/sheet, rule ID, evidence, mức độ, hậu quả, đề xuất sửa, stage ảnh hưởng và trạng thái. Nêu các mục cần tài liệu/đo thêm. Không tự sửa, không ký.
```

### R02 — Review footprint, cơ khí và placement

```text
Review chỉ đọc PCB và schematic [PROJECT]. Đối chiếu footprint với exact package, pad mapping, polarity, pin 1, courtyard, connector orientation, mounting, outline, chiều cao và DFM. Kiểm tra parity và placement theo chức năng: decoupling, crystal, nguồn, PHY/ESD/connector/termination, RF, analog, DDR/BGA, thermal, isolation và reference plane. Dùng placement_courtyard.py, placement_geometry_export.py, expert_review.py, multilayer_review.py; xem trực tiếp geometry/copper/3D nếu có công cụ. Đánh giá khả năng escape, corridor, congestion, stackup, routing plan, style và dependency. So sánh yêu cầu interface V3.6 với constraints V3.5, chỉ rõ vấn đề chưa có dữ liệu. Xuất review/R02_placement.md và findings JSON với ref/coordinates, rule ID, số đo, risk, đề xuất relocation/footprint/corridor và stage cần làm lại. Không di chuyển linh kiện, không sửa board hoặc phê duyệt.
```

### R03 — Review routing và chất lượng layout

```text
Review chỉ đọc routing [PROJECT]. Tạo baseline hash, inventory routing và native DRC; đọc actual .kicad_pro/.kicad_dru, stackup, style profile và plan. Chạy routing_quality_check.py inventory/audit --gate, geometry_review.py, electrical_review.py, engineering_audit.py, routing_strategy.py resolve/plan/corridors theo dữ liệu thực tế. Kiểm tra đầy đủ 44 RQ rules, uniform width, via palette, 45°/90°, neck-down, dangling/stubs, fanout, bus coherence, differential spacing/coupling, length/delay/skew, crosstalk, plane/return continuity, via transitions, zone fills, trace clearance và DFM. Đánh giá theo từng peripheral instance, đặc biệt DDR, USB, PCIe, MIPI, Ethernet, RF, clock và ADC; không áp ngưỡng minh họa. Kiểm tra group snapshots/locks nếu có; phân biệt lỗi thực tế với giới hạn của geometry screen. Xuất review/R03_routing.md và findings JSON, mỗi lỗi có net/group/UUID/layer/vị trí, số đo, giới hạn có nguồn, severity, phương án sửa cục bộ và ảnh hưởng. Không route lại hoặc sửa rule.
```

### R04 — Review engineering, SI/PI/EMC và tối ưu

```text
Review độc lập về engineering và tối ưu trên [PROJECT], chỉ đọc. Kiểm tra 49 EA criteria liên quan, physics_fundamentals, interface profiles, nguồn và load transients, PDN target impedance, decoupling loops, current/thermal budget, clock jitter, setup/hold, package/via delay, termination/channel loss, return paths, split planes, stitching và EMC coupling. Kiểm tra ledger, conflict dispositions, native ERC/DRC/parity và báo cáo baseline/candidate nếu có. Dùng calculators và engineering_pipeline.py/engineering_audit.py trong phạm vi hỗ trợ; ghi rõ model, đơn vị, inputs, nguồn và assumptions. Không gọi screening là simulation. Nêu các yêu cầu IBIS/SPICE/field solver/VNA/oscilloscope/lab hoặc expert review còn thiếu. Xếp lỗi theo tác động chức năng và khả năng sản xuất; không dùng thẩm mỹ để lấn át hard limits. Xuất review/R04_engineering.md, findings JSON và đề xuất thứ tự ECO. Không sửa board, không ký.
```

### R05 — Review tổng thể trước sản xuất

```text
Thực hiện audit độc lập toàn bộ dự án [PROJECT] trước PCBA, chỉ đọc nguồn và evidence. Thực hiện phạm vi R01–R04 (tái sử dụng báo cáo còn đúng hash, không dùng báo cáo stale); kiểm tra 321 tiêu chí kế thừa, 25 nhóm conflict và 136 checklist theo từng interface instance, các numeric bounds, coverage rationale và evidence. Kiểm tra trạng thái workflow, chữ ký, source tree, inventory Stage 1, style/constraints/plan Stage 2, group snapshots Stage 3–5, exact PCB Stage 4, project rules, native strict ERC/DRC/parity và output sản xuất. Kiểm tra BOM, CPL, Gerber, drill, ZIP, release_manifest và hashes, DFM/DFA, hardware test plan. Nếu chưa có release, ghi NOT_GENERATED/UNKNOWN theo thực tế, không tạo file sản xuất trong tác vụ review. Hợp nhất finding trùng lặp, giữ traceability đến từng rule, đưa ra BLOCKED hoặc READY_FOR_HUMAN_REVIEW (không phải approval), liệt kê evidence còn thiếu và stage sớm nhất phải sửa. Xuất review/R05_final_audit.md, findings JSON và ma trận coverage. Không sửa thiết kế, không ký, không tuyên bố đạt SI/PI/EMC nếu chưa có bằng chứng.
```

## C. Sửa thiết kế (ECO có kiểm soát)

### F01 — Lập kế hoạch sửa từ báo cáo review

```text
Đọc các báo cáo review R01–R05 hoặc báo cáo người dùng cung cấp của [PROJECT]. Chưa sửa thiết kế. Xác minh finding trên đúng baseline hash, loại bỏ trùng lặp và xác định nguyên nhân gốc, dependency, mức độ BLOCKER/major/minor hoặc UNKNOWN. Phân chia ECO: schematic/interface/pinmux (Stage 1), footprint/placement/stackup/style/plan (Stage 2), routing (Stage 3), tối ưu cục bộ (Stage 4), release-only (Stage 5). Mỗi ECO có ID, finding liên quan, rule ID, ref/net/UUID/layer/region, thay đổi dự kiến, file được phép sửa, đối tượng bảo vệ, rủi ro, kiểm thử hồi quy, stage sớm nhất phải phê duyệt lại, điều kiện rollback. Không giải quyết xung đột bằng cách giảm hard constraints. Ưu tiên lỗi an toàn điện/chức năng/kết nối/DFM trước thẩm mỹ. Tạo review/ECO_PLAN.md và đề xuất scope theo schema thật (với routing-only xem examples/routing_eco_scope_v33.json). Dừng yêu cầu người dùng chấp thuận chính xác các ECO; không coi việc yêu cầu review là cho phép sửa.
```

### F02 — Sửa schematic/interface và placement có ảnh hưởng upstream

```text
Thực hiện các ECO đã được người dùng chấp thuận: [PHẠM VI]. Giữ baseline, tạo project copy và candidate riêng. Xác định stage sớm nhất bị ảnh hưởng; nếu thay pinmux, topology, nguồn, part/package, inventory hoặc schematic, bắt đầu Stage 1; nếu chỉ placement/footprint/stackup/style/plan thì đánh giá dependency và quay về Stage 2 hoặc sớm hơn khi source tree thay đổi. Không tự sửa manifest hoặc chữ ký để mở gate; thực hiện quy trình hợp lệ hoặc yêu cầu người dùng xử lý khi workflow không có thao tác phù hợp.
Sửa đúng lỗi đã duyệt, cập nhật đồng bộ schematic/PCB/libraries/BOM, pin_nets, inventory, constraints và plan khi có ảnh hưởng. Đọc tài liệu linh kiện gốc. Chạy lại native ERC, XML/pinmux, topology, power budget, parity, placement, interface checks và các kiểm tra liên quan từ stage sớm nhất. So sánh baseline/candidate theo finding identity, báo thay đổi thực tế và tác động downstream. Không tự reroute toàn board hoặc sửa nhóm ngoài scope. Tạo evidence V3.6 cho stage đang thực hiện, chờ phê duyệt trước khi chuyển stage tiếp theo. Nếu không thể sửa trong scope, dừng và đề xuất mở rộng, không tự ý làm.
```

### F03 — Sửa routing-only ECO, giữ schematic và placement

```text
Sửa routing-only theo ECO đã được duyệt [PHẠM VI]. Đọc LEGACY_ROUTING_REPAIR.md, PROFESSIONAL_ROUTING_GUIDE.md và V3.5/V3.6 guides. Tạo immutable baseline và candidate; xác minh approved style profile và scope theo examples/routing_eco_scope_v33.json: baseline_sha256, profile_sha256, exact editable baseline UUIDs, allowed_nets, allowed_layers, region_mm, reviewer và reason. Nếu thiếu scope đã duyệt, dừng ở F01.
Giữ nguyên schematic, footprint, zone definitions, outline, stackup, project rules, net endpoints, protected/locked objects và mọi copper ngoài scope. Chỉ local rip-up/reroute đã cho phép; không whole-board autorouter, không đổi UUID để lách gate. Đồng nhất width/via palette, 45° ordinary bends, tối ưu bus, pair, length/delay/skew và return path theo interface. Không dùng generic GPIO adapter cho high-speed/RF/DDR/BGA/differential. Refill zones và review fill changes. Nếu cần thay arcs/complex vias mà comparator không hỗ trợ, dừng và yêu cầu phương pháp review chính thức khác.
Chạy routing_quality_check.py compare BASELINE CANDIDATE --profile PROFILE --scope SCOPE -o REPORT --gate; chạy audit --gate, native DRC/ERC/parity, engineering/interface checks, group locks/status theo plan. So sánh identity/fingerprint, không chỉ counts. BLOCKED thì loại candidate; LOCAL_GEOMETRY_REVIEW_REQUIRED phải review, không tự chấp nhận; LOCAL_GEOMETRY_NO_NEW_HARD_FINDINGS chỉ xác nhận phép đo cục bộ. Kiểm tra hash file ngoài PCB. Tạo before/after report, scope evidence, danh sách UUID/net thay đổi, rủi ro còn lại và bundle Stage phù hợp; chờ người dùng phê duyệt. Không sửa lỗi ngoài scope kể cả phát hiện trong lúc chạy.
```

### F04 — Xác minh sau sửa và chuẩn bị phê duyệt lại

```text
Xác minh candidate sau ECO [PHẠM VI] so với baseline đã duyệt. Không tạo thêm thay đổi ngoài việc sinh báo cáo. Đối chiếu mỗi finding với bằng chứng mới, kiểm tra đúng phạm vi, hash, native ERC/DRC/parity, routing quality, engineering và từng interface instance. Phân biệt FIXED, STILL_OPEN, REGRESSION, UNKNOWN và NOT_APPLICABLE có căn cứ. Không kết luận FIXED chỉ vì số lượng lỗi giảm; kiểm tra lỗi theo identity và geometry fingerprint. Recheck inventory/plan/style/constraints locks và toàn bộ stage bị ảnh hưởng; yêu cầu chạy lại kiểm tra downstream nếu artifact thay đổi. Nếu candidate có lỗi mới, thiếu evidence hoặc scope violation, giữ baseline và báo BLOCKED. Nếu đủ điều kiện, tạo/hoàn thiện bundle theo từng stage, chờ human review, seal/verify/record và chữ ký riêng từng stage theo workflow. Không ký thay. Chỉ tái sinh PCBA bằng D05 sau khi Stage 4 đã được phê duyệt lại. Xuất review/ECO_VERIFICATION.md, findings JSON và bảng before/after, các file thay đổi, hash và kết luận READY_FOR_HUMAN_REVIEW hoặc BLOCKED.
```

## Phụ lục: lệnh tham chiếu (không thay thế --help)

```bash
SKILL=/absolute/path/to/.agents/skills/kicad-auto-layout
PROJECT=/absolute/path/to/project-copy
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" status
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" check 2 --entry
python3 "$SKILL/scripts/peripheral.py" lint
python3 "$SKILL/scripts/peripheral.py" review "$PROJECT/evidence/peripheral.json" -o "$PROJECT/evidence/peripheral_review.json"
# Ví dụ Stage 1, đường dẫn DESIGN phải trỏ đúng root schematic:
python3 "$SKILL/scripts/engineering_gate.py" template --v36 --stage 1 --design "$PROJECT/BOARD.kicad_sch" --peripheral-project "$PROJECT/evidence/peripheral.json" -o "$PROJECT/evidence/draft.json"
# Chỉ sau khi điền đầy đủ và được người có thẩm quyền review:
python3 "$SKILL/scripts/engineering_gate.py" seal "$PROJECT/evidence/draft.json" -o "$PROJECT/evidence/bundle.json"
python3 "$SKILL/scripts/engineering_gate.py" verify "$PROJECT/evidence/bundle.json" --stage 1 --design "$PROJECT/BOARD.kicad_sch"
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" record 1 engineering_gate evidence/bundle.json
# Người dùng tự thực hiện lệnh ký trên môi trường tin cậy, với khóa ngoài Agent:
# python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" approve 1 --reviewer REVIEWER --note NOTE --private-key /trusted/key
```

Các lệnh chỉ là ví dụ đường dẫn; phải record đủ evidence khác của stage. Khi chạy lại, chọn output mới nếu công cụ không cho overwrite. Các báo cáo review/ và tên findings JSON trong prompt là quy ước đề xuất, không phải schema gate gốc. Đã đối chiếu tài liệu và source workflow V3.6; chưa thử các prompt trên một thiết kế thực tế, chưa chạy native KiCad. Không khẳng định khả năng tự động hoàn tất mọi giao tiếp hoặc tự động ECO. Bộ có 14 prompt tác vụ (5 thiết kế + 5 review + 4 sửa) và 1 prompt chung.
