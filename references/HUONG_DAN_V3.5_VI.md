> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

# Hướng dẫn KiCad Auto Layout Skill V3.5

## Mục tiêu
V3.5 kế thừa nguyên 285 tiêu chí V3.4, bổ sung 36 Routing Strategy Rules (RS-01..36), tổng 321 ID và 25 nhóm tương tác CF-01..25 quản lý riêng. Mục tiêu: xử lý xung đột trước routing, tổ chức theo nhóm tín hiệu, bảo vệ nhóm đã route và ký duyệt có bằng chứng. Không phải 321 kiểm tra tự động độc lập. File `ROUTING_STRATEGY_V35_GUIDE.md` chứa schema thực thi và ví dụ chính xác.

## Cài đặt và dự án cũ
Sao lưu bản cũ ra ngoài `.agents/skills`, giải nén ZIP vào `.agents/skills/`. Chạy `python3 -m unittest discover -s "$SKILL/tests" -q` (cần Python và cryptography như V3.4). Dự án mới dùng `workflow.py init`; với dự án đang có, review-only không migrate. Nếu được phép đổi chuẩn trên bản sao: `python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" upgrade-v35`. Manifest cũ được lưu nguyên byte; snapshot và chữ ký lịch sử giữ lại, các phê duyệt hiện hành mở lại để ký chuẩn mới. Dùng biến môi trường `PCB_AGENT_REQUIRE_V35=1` và public key bên ngoài workspace do người quản trị kiểm soát; private key tuyệt đối không giao Agent.

## 5 Stage
| Stage | Công việc bổ sung | Điều kiện |
|---|---|---|
| 1 | Native XML, `classification.json`, pin function, topology, class memberships | Phân loại đúng mọi net từ XML; không suy đoán theo tên |
| 2 | `routing_plan.json`, `constraints.json`, style, corridor, dependency | Không xung đột numeric; review tính khả thi; khóa plan/style/constraints |
| 3 | Theo lịch, mỗi group có snapshot, lock IDs, evidence, status | Không phá nhóm đã khóa; 44 RQ; native DRC/parity |
| 4 | So sánh before/after, ECO, đánh giá điện trước hình thức | DRC strict PASS, kiểm định lại group và scope |
| 5 | Ledger đủ 321 ID và 25 CF, native release, manifest | Không tự phê duyệt, không dùng báo cáo cũ |

## Các lệnh kiểm tra
```
python3 "$SKILL/scripts/routing_strategy.py" registry --stage 5 -o registry.json
python3 "$SKILL/scripts/routing_strategy.py" resolve constraints.json --style style.json -o resolved.json
python3 "$SKILL/scripts/routing_strategy.py" plan board.kicad_pcb --plan routing_plan.json -o schedule.json
python3 "$SKILL/scripts/routing_strategy.py" corridors board.kicad_pcb --plan routing_plan.json -o corridors.json
python3 "$SKILL/scripts/routing_strategy.py" locks before.kicad_pcb after.kicad_pcb --ids lock_ids.json -o locks.json
python3 "$SKILL/scripts/routing_strategy.py" rank candidate_metrics.json -o ranking.json
```
Mọi file output phải mới; công cụ không ghi đè. Dữ liệu demo trong `examples/routing_strategy_demo/` chỉ dùng kiểm thử. `BLOCKED` nghĩa là không chấp nhận; `COMPATIBLE_DECLARED_SCOPES` chỉ là các giới hạn đã khai báo tương thích; `PLAN_VALID` chỉ là kế hoạch hợp lệ về cấu trúc. Corridor kiểm tra bounding box, không phải xác nhận hình học chính xác. Rank chỉ xếp ứng viên theo hard-check và metric đã cung cấp, không tự chứng minh chúng đúng.

## Chiến lược routing
W0 quy hoạch hành lang; W1 vòng nguồn cục bộ/decoupling/crystal/BGA escape; W2 RF/clock/analog nhạy; W3 high-speed/DDR; W4 phân phối nguồn (dành chỗ dòng lớn ngay W0); W5 bus đồng bộ/điều khiển; W6 GPIO; W7 refill/stitching/tuning/verification. Thứ tự linh hoạt theo topology và dependency, phải được duyệt trước Stage 3. Mỗi nhóm có lớp và nguồn xác minh. P/N là một đơn vị; DDR theo byte lane; không đưa net chuyên biệt vào generic router. Khóa nhóm bằng UUID và fingerprint snapshot, không chỉ đánh dấu LOCKED. Mỗi lần thay đổi kế hoạch/style phải quay lại Stage 2; thay đổi classification phải duyệt lại Stage 1. Không dùng điểm tối ưu để bù vi phạm điện/hình học bắt buộc. Xung đột không giải được: BLOCKED và đề xuất thay đổi có kiểm soát.

## Ký duyệt
Dùng `engineering_gate.py template --v35 --stage N --design DESIGN -o review/draft.json`. Điền ledger và conflict dispositions có bằng chứng, liên kết các file classification/plan/constraints/group_status theo Stage, bổ sung evidence V3.4 cũ, sau đó `seal review/draft.json -o review/gate.json` và `verify review/gate.json --stage N --design DESIGN`. `workflow.py record N engineering_gate review/gate.json` trước người duyệt ký Ed25519. `seal` không phải ký; `verify` chưa thay thế kiểm tra liên Stage trong workflow. Stage 5 dùng đúng PCB Stage 4. Không tự sửa file evidence đã ký.

## Giới hạn
Tự động hóa: numeric intersection theo phạm vi khai báo, class chồng lấn, lịch dependency, nhóm và layer, corridor hình chữ nhật, lock snapshots, coverage. Chưa tự suy luận mọi quan hệ của 321 rule; chưa tự vẽ bus/DDR/RF/diff pair; chưa tính capacity/congestion chính xác hay mô phỏng SI/PI. `route.py` có adapter opt-in cho GPIO một lớp, không kiểm tra chữ ký độc lập; phải xác minh predecessor và signed plan trước khi chạy. Compiler chặn ngoại lệ vùng chưa thể sinh an toàn; native neck-down phải reconcile thủ công, không nới rule. Snapshot chứng minh dữ liệu được giữ nguyên trong lịch khai báo, không chứng minh thời gian thao tác thực tế. 338 unit test Python, trong đó 41 mới, trên fixture nhân tạo; môi trường chưa có kicad-cli, chưa kiểm chứng native KiCad 8/9/10 hoặc PCB thật.
