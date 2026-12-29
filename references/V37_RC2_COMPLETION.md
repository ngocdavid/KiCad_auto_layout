> Historical RC guidance below. V3.7.0 Stable current instructions: `references/V37_STABLE_RELEASE.md`. The Stable archive path is `.pcb-agent-evidence/pre-v37-stable-manifest.json`.

# V3.7 RC2 — hoàn thiện kiến trúc và nghiệm thu

V3.7 RC2 lấy nguyên ZIP V3.7 RC1 làm baseline. Đây vẫn là ứng viên phát hành, không phải bản Stable. Không mở rộng quyền tự động đi dây nhiều lớp hoặc chèn via. Các catalog gốc, Rule ID và nhóm xung đột giữ nguyên.

## 1. Các lệnh mới

```bash
python scripts/skillctl.py --project PROJECT compare BEFORE.kicad_pcb AFTER.kicad_pcb -o PROJECT/review/compare.json
python scripts/skillctl.py --project PROJECT context --stage 3 --inventory PROJECT/evidence/peripheral.json --include-rules -o PROJECT/review/context.md
python scripts/skillctl.py --project PROJECT ledger --stage 5 --inventory PROJECT/evidence/peripheral.json --full --carry-stage1 -o PROJECT/review/full-ledger.json
python scripts/skillctl.py --project PROJECT review BOARD.kicad_pcb --routing-profile STYLE.json --engineering-profile ENGINEERING.json --netlist NETS.xml --native-drc -o PROJECT/review/review.json
```

Lệnh `compare` đối chiếu UUID, fingerprint, net, vật thể khóa trong PCB, fixed content, zone fills; chỉ là sàng lọc ECO, không thay thế scope/lock đã ký, native DRC và engineering gate. `review` chạy các kiểm tra được yêu cầu, không tự phát hiện profile thiếu, không xác nhận SI/PI. Không ghi đè report đã tồn tại.

## 2. Rule-to-evidence draft

`ledger --full` tạo hàng cho 321 tiêu chí nền ở phạm vi Stage phù hợp, 25 nhóm xung đột, các IF và constraints theo instance. Stage 5 có toàn bộ 321 ID nền và mọi IF instance áp dụng; không phải mọi dự án đều có 136 IF rule khác nhau. Có thể dùng `--artifacts artifacts.json --mapping mapping.json`. Ví dụ:

`artifacts.json`: `{"routing_report":"/absolute/path/routing.json"}`

`mapping.json`: `{"RQ-01":["routing_report"]}` (chọn đúng ID thuộc Stage đang làm).

Mapping chỉ tạo `suggested_artifacts`, gồm hash và path, không tạo evidence đã duyệt hoặc ACCEPTED. Reviewer phải xác minh phép đo, scope, source và quyết định; chuyển thủ công các trường hợp lệ vào draft engineering gate, không dùng toàn bộ JSON draft như signed bundle.

## 3. Tài liệu phụ thuộc và carry-forward

```bash
python scripts/skillctl.py --project PROJECT dependencies dependency-paths.json -o PROJECT/review/dependency-hashes.json
python scripts/skillctl.py --project PROJECT dependencies PROJECT/review/dependency-hashes.json --check -o PROJECT/review/dependency-check.json
```

File đầu vào là object `{ "datasheet": "/absolute/path/datasheet.pdf", "tool": "/absolute/path/tool.exe" }`. Công cụ chỉ kiểm tra file đã khai báo; không suy diễn đầy đủ dependency, không chứng minh tài liệu là revision mới nhất, không tự xác nhận carry-forward. `STALE` phải xử lý. Không lưu khóa riêng vào file dependency.

Carry-forward vẫn giới hạn 12 rule schematic tĩnh, chỉ Stage 1 → Stage 5. RC2 yêu cầu bundle Stage 5 chứa các member evidence cùng tên và cùng SHA-256 với origin Stage 1, ngoài chữ ký, intent, schematic tree, policy và origin hash. Reviewer xác minh tài liệu nguồn hiện hành. Nếu source thay đổi, dùng quyết định mới có evidence, không carry. Công cụ không tự sao chép tệp nguồn để tránh sử dụng bản lỗi thời.

## 4. Nâng cấp từ RC1

RC2 thay đổi hash validator của V3.7. Trước khi thay Skill, dùng môi trường RC1 tin cậy để kiểm tra và lưu toàn bộ dự án. Trên **bản sao**, với sự đồng ý của người phụ trách:

```bash
python scripts/workflow.py --project PROJECT reapprove-v37
```

Lệnh lưu nguyên manifest RC1 tại `.pcb-agent-evidence/pre-v37-rc2-manifest.json`, giữ nguyên PCB, schematic và snapshots, tạo manifest V3.7 chưa phê duyệt. Tạo lại evidence và ký từ Stage 1. Không áp dụng lệnh này cho schema V3.6; legacy V3.6 vẫn được giữ nguyên. Không được tự ý chạy migration/reset.

## 5. Native qualification KiCad 10

```bash
python scripts/compiler_fixtures_v37.py /path/to/base-controls
python scripts/native_qualification_v37.py /path/to/base-controls/manifest.json --partial -o controls.json
```

Tạo 12 fixture cho sáu manufacturing floor (track width, clearance, hole size, via diameter, annular width, edge clearance). Các fixture là ví dụ giả lập chưa được KiCad native xác minh. Kết quả phải có đúng violation type và marker custom rule đã khai báo ở negative control; positive không có violation tương ứng. Các violation không liên quan vẫn có thể tồn tại, không phải DRC PASS. Kiểm tra lại type/marker theo report thật nếu KiCad biểu diễn khác. Không điều chỉnh kỳ vọng chỉ để đạt test.

Full qualification cần manifest có từng cặp positive/negative cho 11 compiler field và hai scope (netclass, layer). Các fixture của differential pair, length, via count, skew và scope cần chuẩn bị và review thực tế. Manifest cặp phải có cùng profile, violation type, rule marker và hai board khác nhau. Cross-class overlap vẫn kiểm tra bằng compiler/resolver từ các test hiện có, không dùng native precedence để hợp thức hóa xung đột. Chạy không có `--partial` khi đủ 26 trường hợp. Công cụ sao chép file sang thư mục tạm, sinh candidate bằng cú pháp KiCad 9, lưu báo cáo raw và hash. **Không tự mở khóa compiler KiCad 10** dù controls đạt. Cần đánh giá native độc lập và phát hành code đã nghiệm thu.

## 6. Benchmark và native smoke

```bash
python scripts/benchmark_v37.py BOARD1.kicad_pcb BOARD2.kicad_pcb --project PROJECT --inventory PROJECT/evidence/peripheral.json --repeats 5 -o benchmark.json
python scripts/native_smoke_v37.py BOARD1.kicad_pcb --compare-native -o parity.json
```

Benchmark đo thời gian đọc, số từ và UTF-8 byte của context compact/expanded; không đo token Codex hay năng suất kỹ sư. Native smoke so sánh số track/via/arc, chiều dài, count footprint/pad/net và outer copper pad trong phạm vi extractor; count khớp không chứng minh tọa độ/padstack/courtyard chính xác. RoyalBlue54L-Feather có thể vẫn timeout khi dùng SWIG. Headless inventory chỉ để review; không dùng làm router input. Giữ trạng thái UNKNOWN/READ_PARTIAL khi không hỗ trợ.
