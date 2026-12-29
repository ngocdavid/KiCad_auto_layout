# Bộ prompt V3.8 RC1

15 prompt V3.7.0 dưới đây vẫn là đường thực thi thiết kế có ký duyệt. V3.8 RC1 không thay đổi gate. Chỉ dùng prompt thử nghiệm bổ sung cuối file khi người dùng cho phép.

# Bộ 15 prompt KiCad Auto Layout V3.7.0 Stable

Các prompt ngắn dựa trên policy hiện hành. Dự án V3.7 thử nghiệm dùng `--v37`; dự án legacy giữ `--v36`. Với mọi prompt, nạp CURRENT_POLICY, playbook và nguồn kỹ thuật cần thiết; không tự ký, không tự bỏ gate.

## P00 — Khởi tạo

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Đọc chính sách hiện hành, chọn schema, chạy doctor và status; không tự chuyển đổi hoặc ký. Báo cáo kết quả và nội dung chưa xác minh.

## D01 — Stage 1

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Kiểm kê ngoại vi, exact MPN/package, native XML, ERC, pinmux, nguồn và topology. Xác lập intent và budget; giải quyết mọi phase VERIFY/PLAN, tạo và ghi evidence; dừng trước ký. Báo cáo kết quả và nội dung chưa xác minh.

## D02 — Stage 2

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Xác minh Stage 1; footprint/courtyard/cơ khí, stackup, functional groups, corridor, constraints và plan. Sử dụng native worker đúng capability, khóa plan; lập ledger Stage 2; dừng trước ký. Báo cáo kết quả và nội dung chưa xác minh.

## D03 — Stage 3

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Xác minh Stage 1–2; tạo context nhóm từ plan đã duyệt, dùng candidate đúng phạm vi, audit từng nhóm, snapshot/lock, native DRC và project rules; không dùng headless inventory làm router input; dừng trước ký. Báo cáo kết quả và nội dung chưa xác minh.

## D04 — Stage 4

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Tối ưu trong ECO scope, so sánh baseline, bảo toàn các nhóm khóa, recheck timing/return path, strict zero-violation DRC; dừng trước ký. Báo cáo kết quả và nội dung chưa xác minh.

## D05 — Stage 5

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Xác minh Stage 1–4, exact board Stage 4, DFM/DFA/DFT, đủ 321 ID, 25 CF và mọi IF/constraint; dùng carry-forward chỉ với signed Stage 1 hợp lệ, kiểm tra lại external sources. Xuất và snapshot package; dừng trước ký. Báo cáo kết quả và nội dung chưa xác minh.

## R01 — Review nguyên lý

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Chỉ đọc schematic, kiểm kê toàn bộ peripheral, pin/net, voltage, topology, nguồn, ERC; liệt kê finding với rule, evidence, ảnh hưởng. Báo cáo kết quả và nội dung chưa xác minh.

## R02 — Review placement

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Chỉ đọc footprint, courtyard, mechanical, stackup, grouping, fanout và corridor; đánh dấu geometry unsupported, không sửa. Báo cáo kết quả và nội dung chưa xác minh.

## R03 — Review routing

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Chỉ đọc, dùng metrics/headless inventory, native DRC, kiểm tra width/angle/via/pair/group/locks và actual evidence. Không tự sửa. Báo cáo kết quả và nội dung chưa xác minh.

## R04 — Review engineering

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Chỉ đọc, review PDN, SI/PI, timing, return path, source-specific budgets; không đánh đồng screen với simulation. Báo cáo kết quả và nội dung chưa xác minh.

## R05 — Review toàn bộ

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Thực hiện R01–R04, tổng hợp DFM/DFA/DFT, coverage, findings, blockers và ECO proposal; không tự ký hoặc release. Báo cáo kết quả và nội dung chưa xác minh.

## F01 — ECO plan

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Đọc findings, xác định root cause, phạm vi, protected nets/UUID, affected stages; dùng impact screen thận trọng; dừng để người dùng duyệt phạm vi. Báo cáo kết quả và nội dung chưa xác minh.

## F02 — Sửa schematic/placement

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Chỉ sau khi scope duyệt, trên copy; sửa lỗi được phép, tái xác minh pinmux/intent/plan, quay về Stage phù hợp. Báo cáo kết quả và nội dung chưa xác minh.

## F03 — Sửa routing

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. Chỉ sửa net/region đã duyệt; giữ baseline, dùng native candidate hợp lệ, không route toàn board hoặc import via tự động; kiểm tra regression. Báo cáo kết quả và nội dung chưa xác minh.

## F04 — Kiểm tra sau sửa

Sử dụng Skill `kicad-auto-layout` V3.7.0 Stable. So sánh before/after, xác minh all affected evidence, native ERC/DRC và signed locks; lập kế hoạch reapproval, không tự ký. Báo cáo kết quả và nội dung chưa xác minh.

## Quy định chung bổ sung RC2
Với mọi prompt, ưu tiên `skillctl context` và dùng `--include-rules` khi cần nguyên văn các tiêu chí. Tạo `ledger --full` theo Stage; chỉ dùng artifact mapping làm gợi ý. Khi review, dùng các profile đã xác nhận với `skillctl review`; nếu thiếu profile, ghi rõ giới hạn. Khi sửa, chạy `skillctl compare` trước/sau và xác minh scope, nhóm đã khóa, toàn bộ native ERC/DRC cần thiết. Với carry-forward Stage 5, kiểm tra lại source revision và hash member hiện tại phải khớp origin; nếu không, đánh giá lại. Không tự chạy `reapprove-v37`, không tự sửa compiler hoặc bỏ qua native DRC của KiCad 10 và không dùng headless inventory làm router input.


## RC3 — Tinh chỉnh vận hành
RC3 giữ nguyên policy và validator stamp của RC2. Không reset approval chỉ vì nâng cấp; xác minh trạng thái và evidence hiện tại. Compiler KiCad 10 và hình học headless chưa xác minh vẫn bị giới hạn như RC2.

### Native qualification (khi được yêu cầu)
Chạy `scripts/native_release_v37.py` trên KiCad 10 thật, lưu JSON ở thư mục review mới. Báo cáo đủ 26 control, phiên bản CLI, lỗi ngoài mục tiêu, mã băm và trạng thái. Không sửa fixture để ép PASS; không tự thay đổi chính sách compiler, không coi READY_FOR_HUMAN_NATIVE_REVIEW là phê duyệt PCB.

## Chính sách hiện hành V3.7.0
KiCad 10 compiler đã cho phép sinh candidate, không tự động duyệt. Kiểm tra native trên dự án. Xác minh chữ ký RC cũ bằng đúng bộ công cụ gốc; chỉ reset bằng reapprove-v37 trên bản sao khi người phụ trách đồng ý.


## X01 — Thực nghiệm Safe Layout V3.8 RC1 (không phê duyệt)

Sử dụng module layout_v38 của Skill V3.8 RC1. Đọc V38_SAFE_LAYOUT_GUIDE.md và HUONG_DAN_V3.8_RC1_VI.md. Chạy doctor, xác minh Stage 1/2 hiện hữu nếu có, kiểm tra phạm vi kỹ thuật, trích xuất native geometry trên bản sao, tạo review-template và yêu cầu kỹ sư xác nhận thông số thật. Chỉ chọn net LOW_SPEED hai đầu SMD chưa có copper. Sinh candidate bằng plan và verify; không sửa thiết kế gốc. Chỉ stage --execute khi được phép, trên thư mục cách ly độc lập, giữ nguyên REJECTED_CANDIDATE.txt và raw native DRC. Không tự ký, không dùng headless inventory làm routing input, không chuyển candidate preview vào luồng sản xuất, không tuyên bố native PASS khi chưa chạy KiCad. Báo cáo rõ blocker, giới hạn geometry và kết quả từng net.
