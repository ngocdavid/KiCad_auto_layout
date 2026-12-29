> Historical reference only. For V3.7.0 Stable follow `policy/CURRENT_POLICY.md` and `references/HUONG_DAN_V3.7_VI.md`. Do not use legacy flags with V3.7 manifests.

# HƯỚNG DẪN KICAD AUTO LAYOUT SKILL V3.4
## Physics-Aware Engineering & Signed Quality Gates

V3.4 kế thừa toàn bộ V3.3 và tích hợp tri thức từ PCB Expert V4.2.0 mà người dùng cung cấp. Có 49 tiêu chí EA mới và 8 nguyên lý vật lý đã hiệu chỉnh, tổng 285 mục catalog (có giao nhau, không phải 285 phép kiểm tra tự động). Mục tiêu 90 rule mới ở đề xuất trước được điều chỉnh để không nhân bản các rule chỉ nhằm tăng số lượng.

## 1. Cài đặt

Tại thư mục project Codex, backup Skill cũ ra ngoài thư mục nhận diện Skill:

```bash
mkdir -p .agents/skills .skill-backups
mv .agents/skills/kicad-auto-layout .skill-backups/kicad-auto-layout-v3.3
unzip kicad-auto-layout-v3.4.zip -d .agents/skills/
export SKILL="$(realpath .agents/skills/kicad-auto-layout)"
export PROJECT=/absolute/path/to/project-copy
python3 -m unittest discover -s "$SKILL/tests" -q
python3 "$SKILL/scripts/kicad_capabilities.py"
```

Python standard library dùng cho các module đo mới; workflow vẫn cần `cryptography` (Ed25519) như V3.3. Các bước native ERC/DRC/export cần KiCad CLI trên máy thiết kế. Tool probe không phải chứng nhận tương thích phiên bản. Compiler đang hỗ trợ sinh rule candidate KiCad 8/9, không tự bật KiCad 10.

## 2. Hai chế độ khi dùng dự án cũ

**Review Only:** giữ nguyên toàn bộ project gốc, chữ ký, hồ sơ sản xuất. Chạy audit V3.4 trên bản sao; không cần khởi tạo lại workflow, không cần đổi schema chỉ để review.

**Nâng cấp kiểm định V3.4:** sau khi người thiết kế đồng ý, trên bản sao dự án:

```bash
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" status
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" upgrade-v34
export PCB_AGENT_REQUIRE_V34=1
export PCB_AGENT_PUBLIC_KEY_FILE=/trusted/external/public.pem
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" status
```

Lệnh nâng cấp lưu nguyên file manifest cũ vào `.pcb-agent-evidence/pre-v34-manifest.json`, giữ lại snapshot/evidence và chủ động mở lại các Stage để review, ký theo chuẩn mới. Không phải thiết kế lại 5 Stage; chỉ bổ sung và xác minh evidence, thực hiện ECO khi cần. Báo cáo ERC/DRC cũ chưa có provenance mới phải chạy lại. Không xóa hoặc sửa bằng tay thư mục evidence. Dự án mới chạy `workflow.py --project "$PROJECT" init` (schema V3.4 mặc định). Khóa ký riêng luôn ngoài Agent; thiết lập `PCB_AGENT_REQUIRE_V34=1` ở môi trường chạy tin cậy để không vô tình quay về workflow legacy.

## 3. Kiểm tra nhanh V3.4 trên fixture đi kèm

```bash
mkdir -p /tmp/pcb-v34-demo
python3 "$SKILL/scripts/engineering_pipeline.py" \
  "$SKILL/examples/routing_quality_demo/candidate.kicad_pcb" \
  --style "$SKILL/examples/routing_quality_demo/style.json" \
  --engineering "$SKILL/examples/engineering_profile_v34.json" \
  --out-dir /tmp/pcb-v34-demo/run-001 --project-id demo --candidate-id C001
```

Kết quả `routing_quality.json`, `engineering.json`, `telemetry.jsonl`, `pipeline_summary.json`. Fixture chỉ là PCB nhân tạo; không dùng profile của nó cho bo thật. `REVIEW_REQUIRED` nghĩa là hoàn thành phép sàng lọc, không phải native PASS. `BLOCKED` nghĩa là ít nhất một kiểm tra đã khai báo bị lỗi hoặc thiếu dữ liệu/vi phạm hình học.

## 4. Quy trình 5 Stage

| Stage | Hướng dẫn mới | Công cụ |
|---|---|---|
| 1 SCH | topology theo chân, PDN theo rail, USB-C/CAN/Ethernet/DDR/MIPI theo đúng linh kiện | `native_netlist_export.py`, `schematic_topology_audit.py`, native ERC |
| 2 Placement | xác minh stackup, BGA/HDI, tụ nguồn/mass; khóa style profile thực tế | `engineering_audit.py`, `routing_style_extract.py`, `project_bootstrap.py` (candidate) |
| 3 Routing | giữ 44 RQ, width/via/45°, timing endpoint, return via, reference fill, edge | `routing_quality_check.py`, `engineering_pipeline.py`, native DRC |
| 4 Optimize | sửa cục bộ, so sánh ECO, kiểm tra strict DRC và kỹ thuật | `routing_quality_check.py compare`, `engineering_audit.py`, native DRC |
| 5 PCBA | giữ snapshot/hash, native export, final engineering review | `pcba_release.py`, `engineering_gate.py`, `workflow.py` |

V3.4 chưa tự tối ưu placement/routing bằng thuật toán mới; các thuật toán cũ tiếp tục sử dụng trong phạm vi được hỗ trợ. Những phép kiểm tra mới giúp đánh giá thiết kế tốt hơn về vật lý và kỹ thuật, nhưng không thay thế chuyên gia hoặc SI/PI/EMC simulation.

## 5. Profile và audit thực tế

Tạo engineering profile từ `examples/engineering_profile_v34.json` và thay toàn bộ giá trị, net, endpoint, source, nhóm timing bằng dữ liệu dự án. Không gán tự động width/impedance/via, không dùng hệ số 5,87/6,87 ps/mm hay 10,5 ps/via cho mọi stackup. Profile chỉ được đánh dấu `reviewed:true` khi đã xác minh nguồn, người review và giới hạn thực tế. Mỗi check có ID riêng, `source`, tham số có đơn vị. Tham khảo bảng trường đầy đủ tại `ENGINEERING_V34_GUIDE.md`.

Ví dụ minh họa PDN 1,2 V, ngân sách dao động 36 mV, bước dòng 2 A: Ztarget = 18 mΩ. Đây không phải yêu cầu của mọi rail 1,2 V. Mô hình RLC có ESR/ESL chỉ đánh giá các mẫu tần số đã cung cấp, không tự chứng minh chống cộng hưởng hoặc ổn định VRM.

```bash
python3 "$SKILL/scripts/engineering_audit.py" "$PROJECT/board.kicad_pcb" \
  --profile "$PROJECT/review_v34/stage3/profile.json" \
  -o "$PROJECT/review_v34/stage3/engineering_report.json"
```

Nếu có topology checks thêm `--netlist /path/netlist.xml`. Chạy `native_netlist_export.py` để tạo XML và manifest gắn SHA với schematic và cây nguồn. Không chỉ dựa trên tên linh kiện hoặc đếm số resistor/TVS. Stage 1 profile chỉ chứa `rails`/`topology`; Stage 2 chỉ khai báo phép đo phù hợp bo đang placement; Stage 3/4/5 bổ sung timing, return path, via và các phép đo thực sự có đủ dữ liệu.

`FAIL` hoặc `UNKNOWN` ở check đã khai báo sẽ chặn gate. `REVIEW`, `ESTIMATE_ONLY`, `MODEL_SAMPLES_BELOW_TARGET`, `CENTERLINE_SAMPLES_COVERED`, `PROXIMITY_OK` là kết quả giới hạn phạm vi, cần review kỹ thuật. Không quy đổi thành PASS tổng thể. Chỉ dùng `limit_kind:hard` nếu ngân sách thực tế đã được xác minh; vượt giới hạn model sẽ FAIL. Khi thiếu công cụ native/field solver, ghi UNKNOWN và cung cấp bằng chứng độc lập phù hợp thay vì tự giả định.

## 6. Cơ chế ký duyệt mới

V3.4 bổ sung evidence `engineering_gate` bắt buộc cho 5 Stage. Agent lập dự thảo, gắn bằng chứng; người thiết kế xác nhận quyết định, Agent chỉ record; người duyệt giữ khóa riêng và ký.

Ví dụ Stage 3, sau khi có board, DRC, routing report, electrical review, project rules và engineering audit:

```bash
N=3
B="$PROJECT/review_v34/stage${N}/bundle"
mkdir -p "$B"
python3 "$SKILL/scripts/engineering_gate.py" template --stage "$N" \
  --design "$PROJECT/board.kicad_pcb" -o "$B/draft.json"
```

Đặt các file bằng chứng thực vào B. Ví dụ `style.json` là profile đã duyệt ở Stage 2, `profile.json` là engineering profile của Stage 3, `engineering_report.json` là báo cáo đã thực thi, các PDF/datasheet/note là tài liệu chứng minh tương ứng. Không tự khai reviewer hoặc kết luận thay người duyệt. Trong `draft.json`:

- Điền reviewer, `engineering_profile`, `routing_profile` bằng tên file tương đối. Nếu có topology, điền `netlist` và `netlist_export` là hai file thực xuất native; nếu ECO routing-only, đặt `routing_only_eco:true`, `eco_baseline`, `eco_scope`.
- `decisions`: từng rule có `id`, `decision` ACCEPTED/NOT_APPLICABLE, `rationale` cụ thể, `evidence` là danh sách đường dẫn tương đối. Không bỏ mục hoặc tự ghi N/A khi thiếu dữ liệu.
- `check_decisions`: mỗi ID phép đo khai báo đã chạy cần disposition ACCEPTED, giải thích, evidence. Đây là chấp nhận kết quả/giới hạn mô hình của người có thẩm quyền, không phải biến UNKNOWN thành PASS. Nếu không có mô hình áp dụng, ghi lý do `no_model_reason` và vẫn phải có bằng chứng review toàn bộ rule áp dụng.
- `files_sha256` được lệnh seal tính. Không tự chỉnh SHA để che thay đổi.

```bash
python3 "$SKILL/scripts/engineering_gate.py" seal "$B/draft.json" -o "$B/gate.json"
python3 "$SKILL/scripts/engineering_gate.py" verify "$B/gate.json" --stage "$N" --design "$PROJECT/board.kicad_pcb"
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" record "$N" engineering_gate "$B/gate.json"
```

Các evidence thường phải record trước (đặc biệt board/schematic). Native `native_check.py` cần dùng tên báo cáo mới, không tái sử dụng native JSON cũ. Stage 3/4 báo cáo phải khớp SHA PCB, nguồn schematic/library và cấu hình KiCad `.pro/.dru`; Stage 4 phải strict DRC PASS. Stage 5 dùng chính PCB đã ký Stage 4; release manifest phải khớp thiết kế và ZIP fab/assembly. Workflow tự kiểm tra lại phép đo geometry và engineering từ snapshot trước khi ký, đồng thời kiểm tra companion hashes. Nếu style profile thay đổi (kể cả ngoại lệ), phải phê duyệt lại từ Stage 2.

Người duyệt ký trong terminal riêng tin cậy:

```bash
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" approve "$N" \
  --reviewer "PCB Reviewer" --note "Reviewed exact evidence" --private-key /secure/private.pem
python3 "$SKILL/scripts/workflow.py" --project "$PROJECT" check "$N"
```

Lệnh seal/verify không ký. Ed25519 xác thực bản evidence và quyết định, không chứng minh rằng người duyệt đã đánh giá đúng kỹ thuật. Không cung cấp khóa riêng cho Agent.

## 7. Sửa PCB cũ bằng V3.4

Review cả 5 Stage trước, lập ECO, nhóm lỗi theo nguyên nhân gốc, khóa baseline/đối tượng được bảo vệ, duyệt phạm vi rồi sửa theo Stage sớm nhất bị ảnh hưởng. Với routing-only, sử dụng `routing_quality_check.py compare` và đính baseline/scope vào gate. Nếu thay đổi schematic, placement, stackup, rules hoặc zone definitions ngoài ECO thì dùng workflow phù hợp thay vì giả dạng routing-only. Không reroute toàn bo chỉ để làm đẹp. Giữ width/via/45° và các đặc tính điện của phần đã duyệt. Refill vùng đồng, kiểm tra parity/DRC và review trước/sau. Không tự giảm constraint hoặc chấp nhận thay đổi không có bằng chứng.

## 8. Phạm vi đã triển khai và giới hạn

Đã có headless board model, topology assertions, PDN RLC, timing endpoint và groups, BGA pad screen, decoupling pin screen, stackup, via span/stub/microvia, via proximity, filled-plane sampling, edge và stitching screen, setup candidate, telemetry pipeline và signed evidence. Các phép hình học là screening; không có field solver, native copper connectivity proof, tự động fanout hoặc tối ưu layout mới. IPC/SWIG mới chỉ dò khả năng cài đặt, chưa có backend mới. Hỗ trợ KiCad 10 chỉ ở mức kiến thức/probe; chưa chứng nhận native. Kiểm thử 297 trường hợp Python gồm 241 hồi quy V3.3 và 56 mới trên dữ liệu nhân tạo; cần kiểm thử native 8/9/10, PCB thật và kiểm định chuyên gia trước sản xuất. Không sao chép script hoặc raw DRC template từ nguồn PCB Expert V4.2.0 vào runtime.

Đọc thêm `references/ENGINEERING_V34_GUIDE.md`, `references/PROMPTS_V3.4_VI.md`, `references/STAGE_INDEX.md` và `references/ROUTING_QUALITY_STANDARD.md`.
