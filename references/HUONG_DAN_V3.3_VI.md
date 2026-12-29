> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

# KiCad Auto Layout Skill V3.3 — Hướng dẫn Routing Quality

**Nâng cấp trực tiếp từ V3.2:** 52 Expert Rules + 140 Multilayer Review Criteria + 44 Routing Quality Rules (RQ-01…RQ-44). Tổng 236 mục catalog, có nội dung giao nhau; không phải 236 phép kiểm tra tự động. Không thay đổi cơ chế 5 Stage, ký Ed25519 và bản sửa lỗi release manifest V3.1.

## 1. Cài đặt

Đặt bản backup ngoài thư mục `.agents/skills` để không tạo hai Skill trùng tên. Ví dụ chạy từ thư mục dự án Codex:

```bash
mkdir -p .agents/skills .skill-backups
mv .agents/skills/kicad-auto-layout .skill-backups/kicad-auto-layout-v3.2
unzip /duong/dan/kicad-auto-layout-v3.3.zip -d .agents/skills/
export SKILL="$(realpath .agents/skills/kicad-auto-layout)"
(cd "$SKILL" && python3 -m unittest discover -s tests -q)
```

Các script mới dùng Python chuẩn 3.10+; những công cụ V3.2 cũ giữ yêu cầu KiCad CLI, pcbnew và thư viện cryptography tương ứng. Test Python không thay thế kiểm chứng native KiCad.

## 2. Review mạch cũ trước khi sửa

Chỉ làm trên bản sao đầy đủ của dự án. Giữ bản gốc và evidence không thay đổi. Đặt tên file `.kicad_pcb` thực tế theo dự án.

```bash
python3 "$SKILL/scripts/routing_quality_check.py" inventory board.kicad_pcb -o review_v33/inventory.json
cp "$SKILL/examples/routing_style_profile_v33.json" review_v33/style.json
```

Inventory thống kê chiều rộng dây theo net/layer, kích thước và span via, UUID, tọa độ, trạng thái khóa và fingerprint đối tượng. Đây là quan sát từ PCB, không phải profile đã phê duyệt. Sửa `style.json` theo thông số kỹ thuật thực tế: số lớp, tên Net Class hiệu lực, mapping chính xác mọi routed net, kích thước dây cho từng lớp, clearance, via palette, quy tắc ngoại lệ. Profile mẫu 2L/4L/6L/8L đều chưa được duyệt (`reviewed:false`). Chỉ người phụ trách kỹ thuật xác nhận profile; không chuyển thành true để né kiểm tra.

```bash
python3 "$SKILL/scripts/routing_quality_check.py" audit board.kicad_pcb \
    --profile review_v33/style.json -o review_v33/before.json --gate
```

Báo cáo trả về Rule ID, UUID, net, layer, tọa độ và giá trị thực tế/kỳ vọng. `--gate` trả exit code 2 nếu có FAIL/UNKNOWN thuộc phép kiểm tra tự động hoặc board rỗng. Đọc `coverage` của đủ 44 rule và danh sách `skipped_corner_details`; các tiêu chí chưa đo được vẫn cần xác minh thủ công.

## 3. Sửa routing cục bộ

Dùng `examples/routing_eco_scope_v33.json` làm mẫu. Người thiết kế duyệt `baseline_sha256` và `profile_sha256` lấy từ các báo cáo, danh sách UUID cũ được sửa, `allowed_nets`, `allowed_layers`, `region_mm=[xmin,ymin,xmax,ymax]` và lý do. Toàn bộ đối tượng baseline ngoài danh sách bị bảo vệ. Việc thay đổi placement, schematic, stackup, vùng đồng theo thiết kế hoặc custom rules phải theo workflow cũ, không dùng chế độ routing-only để vượt qua.

Agent sửa trên candidate riêng: đi H/V/45°, không bẻ trực tiếp 90° ở góc thông thường, đúng bề rộng chuẩn và via palette, chỉ thu nhỏ ở vùng escape được chấp thuận. Không xóa cả board routing. Không sửa khi chưa được duyệt phạm vi. Refill zones và kiểm tra native.

```bash
python3 "$SKILL/scripts/routing_quality_check.py" compare baseline.kicad_pcb candidate.kicad_pcb \
    --profile review_v33/style.json --scope review_v33/scope.json \
    -o review_v33/eco-compare.json --gate
python3 "$SKILL/scripts/routing_quality_check.py" audit candidate.kicad_pcb \
    --profile review_v33/style.json -o review_v33/after.json --gate
```

Dùng tên output mới mỗi lần chạy. Nếu BLOCKED, bỏ candidate, giữ baseline. Không tự động ghi đè/rollback file nguồn. `LOCAL_GEOMETRY_REVIEW_REQUIRED` có thể do tồn tại lỗi cũ ngoài vùng sửa, tăng số bend/via/chiều dài hoặc thay đổi zone fill; cần giải thích kỹ thuật, không coi là hoàn tất. Khi phát hành, audit đầy đủ trên board cuối, không chỉ scope ECO.

## 4. Cưỡng chế chiều rộng với Native DRC

```bash
python3 "$SKILL/scripts/routing_width_compile.py" \
    --profile review_v33/style.json --engineering-profile review_v33/engineering.json \
    --out-dir review_v33/width-drc-candidate
```

`engineering.json` là profile V3.2 có stackup, giới hạn nhà máy và constraint đã xác minh. Compiler sinh `.kicad_dru` candidate với `track_width (min W) (opt W) (max W)` theo Net Class/Layer. Không tự cài hoặc ghi đè rule dự án. Nếu scope rule cũ chồng lặp, phải giải quyết xung đột bằng review, không nới rule. Kiểm tra cú pháp và DRC dương/âm trên KiCad 8/9 thật, nhất là trường hợp đa Net Class và ngoại lệ neck-down. Via và góc cua kiểm tra bằng audit độc lập. Tham khảo tài liệu chính thức KiCad: https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html.

## 5. Kết quả và giới hạn

- `MEASURED_CHECKS_PASS`: chỉ phép đo đã chạy không phát hiện lỗi bắt buộc/UNKNOWN, không phải PCB đã đạt mọi rule.
- `REVIEWED_EXCEPTION` hoặc `MANUALLY_REVIEWED`: ngoại lệ hoặc bằng chứng thủ công gắn với fingerprint, reviewer, lý do và nguồn; không phải chữ ký Ed25519 hoặc tự động PASS.
- Rule 45° và width áp dụng chính xác cho segment; góc pad/via/nhánh T, arcs và các hình học phức tạp cần kiểm tra riêng. Bus spacing chỉ đo trong corridor được khai báo với đoạn thẳng song song.
- Không mô phỏng SI/PI/EMC, không bảo đảm impedance, thermal hay khả năng sản xuất. Không có autorouter mới hoặc tự sửa 44 rule. `workflow.py` không thay đổi; gate mới là lệnh độc lập và yêu cầu bắt buộc trong hướng dẫn Agent, chưa phải điều kiện chữ ký tự động trong workflow. Người review phải dùng báo cáo thực tế khi record evidence và ký duyệt.

Dùng bộ 9 Prompt V3.3 hoặc Prompt L trong `references/PROMPTS_V3.3_VI.md` cho dự án cũ. Xem `references/PROFESSIONAL_ROUTING_GUIDE.md`, `ROUTING_QUALITY_STANDARD.md`, `LEGACY_ROUTING_REPAIR.md` và demo `examples/routing_quality_demo/` (fixture nhân tạo, không chế tạo).
