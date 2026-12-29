# Báo cáo Nghiệm thu Kỹ thuật & Kiểm thử KiCad 10 Native — `kicad-auto-layout` V3.7 RC4

- **Gói kiểm thử**: `kicad-auto-layout-v3.7-native-rc4.zip` (`580,175` bytes)
- **SHA-256 gói ZIP**: `9a62566293513f94782c9e8e9215e0d088f88bc5c5a420485f04c6cf2108989c`
- **Thời điểm thực thi**: `2026-12-07` (`UTC+07:00`)
- **Môi trường thực thi thực tế**:
  - Hệ điều hành: `Linux-6.8.0-151-generic-x86_64-with-glibc2.39` (Ubuntu 24.04)
  - Core Python: `Python 3.12.3` (`/usr/bin/python3`), `cryptography 41.0.7`
  - KiCad CLI Native: `/usr/bin/kicad-cli` — phiên bản **`10.0.8`** (`SHA-256: a2625a7d5c3fc5be5e892927d0c0580ff1583f7afff32fc6e0f615bd316a7481`)
  - KiCad Python SWIG (`pcbnew`): **`10.0.8-10.0.8~ubuntu24.04.1`** (`courtyard_cache_api: true`, `load_board_api: true`)
- **Định danh chính sách & bộ thẩm định (`policy_stamp`)**:
  - `policy_sha256`: `c1cf9237bedfcc7f011d188b6a82bce7abe5de4c791ba796d17fa19cfe8d6bdd` *(khớp 100% RC2/RC3/RC4)*
  - `validator_sha256`: `d32439bff8252c745878f539ba1b98d9cb6c86109c2150d0f1f82159f078562a` *(khớp 100% RC2/RC3/RC4)*
  - Bảo toàn catalog: **33/33** tệp JSON catalog (`457` tiêu chí + `25` nhóm xung đột) trùng khớp từng byte với V3.6.2.

---

## 1. Bảng tổng hợp kết quả toàn bộ các hạng mục kiểm thử

| Mã bài test | Hạng mục kiểm thử | Công cụ / Lệnh thực thi | Kết quả | Tệp dữ liệu gốc (trong `raw/`) |
|---|---|---|---|---|
| **T0** | Truy xuất nguồn gốc gói, môi trường & 33 catalog SHA-256 | Kiểm toán tự động SHA-256 | **PASS (33/33 khớp byte)** | `00_package_and_env_provenance.json` |
| **T1a** | Quét chất lượng tĩnh biến toàn cục Python | `python3 -P scripts/static_quality_v362.py` | **PASS_SCREEN** (`134` tệp `.py`, `0` lỗi) | `01_static_quality.json` |
| **T1b** | Kiểm thử tạo môi trường ảo độc lập | `python3 scripts/bootstrap.py --no-install` | **PASS** (tạo `.venv` sạch & chạy `doctor`) | `01b_bootstrap_test.json` |
| **T2a** | Kiểm toán `PYTHONSAFEPATH=1` (`python3 -P`) trên toàn bộ 64 script | `python3 -P scripts/<name>.py --help` | **53 / 64 PASS** *(10 script cũ + `native_worker` ghi nhận tại Mục 4)* | `02_safe_path_cli_audit.json` |
| **T2b** | Toàn bộ Unit & Regression Tests (V2.7 → V3.7 RC4) | `python3 -m unittest discover -s tests -v` | **476 / 476 PASS** (`23.479s`) | `03_unittest_verbose.txt`, `03_unittest_summary.json` |
| **T3** | Chẩn đoán môi trường & Probe PCB Native KiCad 10.0.8 | `python3 scripts/doctor.py --require-native --probe-board` | **SMOKE_VALIDATED** (`core_ready: true`, `native_discovered: true`) | `04_doctor_native_probe.json` |
| **T4** | **Nghiệm thu chính tắc 26 ca Custom DRC trên KiCad 10.0.8** | `python3 -P scripts/native_release_v37.py --kicad-cli kicad-cli` | **READY_FOR_HUMAN_NATIVE_REVIEW (26 / 26 khớp)** (`68.479s`) | `05_native_release_26_controls.json`, `05b_native_26_controls_matrix.json` |
| **T5** | Thăm dò biên dịch độ rộng dây trên KiCad 10.0.8 | `python3 -P scripts/compiler_probe_v37.py` | **WIDTH_PROBE_PASS** (`2 / 2`) | `06_compiler_probe_width.json` |
| **T6a** | Đối chiếu Headless vs Native (`pcbnew` + `kicad-cli`) trên board mẫu | `python3 scripts/native_smoke_v37.py --compare-native` | **METRICS_MATCH** & **COUNTS_MATCH_ONLY** | `07_smoke_parity_demo_baseline.json`, `07_smoke_parity_demo_candidate.json` |
| **T6b** | Đối chiếu Headless vs Native trên PCB 4 lớp phức tạp lưu bởi KiCad 10 (`version 20260206`) | Padstack pad/via, `F.Cu` 90° & `B.Cu` 45°, cung tròn, paste-only pad, keepout đa lớp, `PCB_GROUP`, courtyard exception | **METRICS_MATCH** (`7.221 mm` = `7.221 mm`), **sai số tâm pad `F.Cu` = `0 nm`** | `08_smoke_parity_kicad10_complex.json`, `08b_kicad10_complex_coordinate_audit.json` |
| **T7** | **Luồng E2E 5 Stage V3.7 ký số Ed25519 + Xuất chế tạo PCBA thật trên KiCad 10.0.8** | Native ERC (`0` lỗi), XML netlist, SWIG courtyard, `route.py` + `apply_routes.py --apply`, DRC `--schematic-parity` (`0` lỗi), `pcba_release.py --execute` (Gerber/Drill/BOM/Pos/STEP/PDF), Carry-forward Stage 1→5 | **ALL 5 STAGES APPROVED** (`24` tệp chế tạo PCBA xuất thành công) | `09_native_e2e_5stage_v37_release.json` |
| **T8** | Đo hiệu năng đọc Headless & kích thước Context V3.7 | `python3 -P scripts/benchmark_v37.py --repeats 5` | **0.47 ms – 2.29 ms / lần đọc**; Context compact giảm **81.5% – 93.7%** | `10_benchmark_v37.json` |

---

## 2. Phân tích chi tiết 26 Ca Nghiệm thu Compiler Custom DRC trên KiCad 10.0.8 (`T4`)

Trình chạy chính tắc `scripts/native_release_v37.py` đã sinh 26 mẫu thử trong thư mục cô lập (bản sao đối chứng được xuất kèm tại `fixtures_26_controls/`), kiểm tra đọc headless (`26/26 READ_VALIDATED`), chạy `kicad-cli 10.0.8 pcb drc --severity-all --format json --exit-code-violations` và hậu kiểm nghiêm ngặt marker, severity, exclusion, connectivity và SHA-256:

| Nhóm tính năng (`feature`) | Rule Marker | Ca Dương (`positive`) | Ca Âm (`negative`) — Thông điệp lỗi thực tế từ KiCad 10.0.8 | Unconnected (Adv) | Kết luận |
|---|---|---|---|---|---|
| `annular_width` | `FAB_annular_width` | `0` lỗi đích | `Annular width (rule 'FAB_annular_width' min annular width 0.1500 mm; actual 0.0750 mm)` | `0` | **MATCH** |
| `clearance` | `FAB_clearance` | `0` lỗi đích | `Clearance violation (rule 'FAB_clearance' clearance 0.2000 mm; actual 0.1000 mm)` | `0` | **MATCH** |
| `edge_clearance` | `FAB_edge_clearance` | `0` lỗi đích | `Board edge clearance violation (rule 'FAB_edge_clearance' clearance 0.5000 mm; actual 0.1000 mm)` | `0` | **MATCH** |
| `hole_size` | `FAB_hole_size` | `0` lỗi đích | `Hole size out of range (rule 'FAB_hole_size' min hole 0.2500 mm; actual 0.1500 mm)` | `0` | **MATCH** |
| `track_width` | `FAB_track_width` | `0` lỗi đích | `Track width (rule 'FAB_track_width' min width 0.3000 mm; actual 0.1000 mm)` | `0` | **MATCH** |
| `via_diameter` | `FAB_via_diameter` | `0` lỗi đích | `Via diameter (rule 'FAB_via_diameter' min diameter 0.6000 mm; actual 0.5000 mm)` *(kèm `FAB_annular_width` 0.10 mm)* | `0` | **MATCH** |
| `diff_pair_gap` | `PROJECT_000_diff_pair_gap` | `0` lỗi đích (gap `0.40 mm` trong `[0.35, 0.60]`) | `Differential pair gap out of range (PROJECT_000_diff_pair_gap minimum gap 0.3500 mm; actual 0.2500 mm)` | `0` | **MATCH** |
| `diff_pair_uncoupled` | `PROJECT_000_diff_pair_uncoupled` | `0` lỗi đích | `Differential uncoupled length too long (PROJECT_000_diff_pair_uncoupled maximum uncoupled length 2.0000 mm; actual 15.3137 mm)` | `0` | **MATCH** |
| `length` | `PROJECT_000_length` | `0` lỗi đích (`8.0 mm <= 12.0 mm`) | `Track length out of range (rule 'PROJECT_000_length' max length 12.0000 mm; actual 18.0000 mm)` | `0` | **MATCH** |
| `skew` | `PROJECT_000_skew` | `0` lỗi đích (`20 mm` vs `20 mm`) | `Skew between tracks out of range (rule 'PROJECT_000_skew' max skew 1.0000 mm; actual -5.0000 mm; target net length 25.0000 mm (from PAIR_N); actual 20.0000 mm)` | `0` | **MATCH** |
| `via_count` | `PROJECT_000_via_count` | `0` lỗi đích (`1` via `<= 1`) | `Too many vias on a connection (rule 'PROJECT_000_via_count' max count 1; actual 2)` | `0` | **MATCH** |
| `netclass_scope` | `PROJECT_000_track_width` | `0` lỗi đích (`TEST` `0.8 mm`; witness `Default` `0.4 mm` không bị bắt nhầm) | `Track width (rule 'PROJECT_000_track_width' min width 0.6000 mm; actual 0.4000 mm)` (chỉ bắt net thuộc `TEST`) | `0` | **MATCH** |
| `layer_scope` | `PROJECT_000_track_width` | `0` lỗi đích (`F.Cu` `0.8 mm`; witness `B.Cu` `0.4 mm` cùng lớp `TEST` không bị bắt nhầm) | `Track width (rule 'PROJECT_000_track_width' min width 0.6000 mm; actual 0.4000 mm)` (`A.hasNetclass('TEST') && A.Layer == 'F.Cu'`) | `0` | **MATCH** |

**Đánh giá rà soát kỹ thuật đối với các cảnh báo phụ (non-target warnings) trong báo cáo DRC thô:**
1. Trên 12 ca sàn chế tạo cơ sở (`FAB_*`): Chỉ xuất hiện `track_dangling(warning)` hoặc `via_dangling(warning)` do mẫu thử chỉ đặt đoạn dây/via cô lập theo đúng thiết kế kiểm thử hình học tối giản.
2. Trên 14 ca nâng cao (`PROJECT_000_*`): `unconnected_items = 0` tuyệt đối trên cả 14 ca. Các cảnh báo phụ chỉ gồm `lib_footprint_issues(warning)` (do footprint giả lập `Fixture:Endpoint` nhúng trực tiếp trong PCB không khai báo `fp-lib-table`) và `nonmirrored_text_on_back_layer(warning)` (do chữ `Reference` trên lớp `B.Fab` chưa bật cờ `(justify mirror)` ở `via_count` và `layer_scope`). Không có bất kỳ lỗi cấu trúc, chập mạch hay loại trừ rule ngầm nào.
3. **Kết luận nghiệm thu Compiler**: Cú pháp `.kicad_dru` do `constraint_compiler/compiler.py` sinh ra tương thích hoàn toàn với **KiCad 10.0.8** trên toàn bộ 11 trường ràng buộc và 2 bộ chọn phạm vi (`A.hasNetclass(...)`, `A.Layer == '...'`), đủ căn cứ thực nghiệm để mở khóa `kicad_major: 10` trong bản phát hành **V3.7.0 Stable** tiếp theo.

---

## 3. Kiểm chứng Tương thích Định dạng S-Expression Mới của KiCad 10 (`version 20260206`) & Luồng 5 Stage

1. **Định dạng PCB KiCad 10 (`(version 20260206)`)**:
   - Khi `pcbnew 10.0.8` lưu bảng mạch, KiCad 10 bỏ bảng khai báo `(net <id> "<name>")` ở đầu file và ghi trực tiếp `(net "<name>")` vào từng `pad`, `segment`, `via`, `arc`, `zone`, đồng thời thêm các thuộc tính via/setup mới (`tenting`, `covering`, `plugging`, `capping`, `filling`) và cấu trúc `(padstack (mode custom) ...)`.
   - Cả `board_model/reader.py`, `routing_quality/board.py` và `engineering/model.py` đều đọc chính xác 100% file lưu bởi KiCad 10.0.8, khớp hoàn toàn với `pcbnew` native (`track_length_mm = 7.221 mm`, khớp số lượng footprint/pad/net/outer_copper_pads/via/track, tọa độ tâm pad trên `F.Cu` khớp tuyệt đối với sai số **`0 nm`**, và gắn đúng các cờ bảo toàn bất định `BACKSIDE_TRANSFORM_UNVERIFIED`, `PAD_GEOMETRY_UNSUPPORTED`, `VIA_PADSTACK_UNSUPPORTED`).
2. **Luồng E2E 5 Stage V3.7 & Xuất gói chế tạo PCBA (`pcba_release.py --execute`)**:
   - Cả 8 lệnh xuất chế tạo native trên `kicad-cli 10.0.8` (`sch erc`, `pcb drc --schematic-parity`, `sch export bom`, `pcb export gerbers`, `pcb export drill`, `pcb export pos`, `pcb export step`, `sch export pdf`) chạy thành công (`rc = 0`), sinh đủ **24 tệp chế tạo** (Gerber các lớp, `.gbrjob`, `.drl`, `board.step`, `schematic.pdf`, `bom.csv`, `positions.csv`, `fab_package.zip`, `assembly_package.zip`, `release_manifest.json`) và hoàn tất ký số Ed25519 xuyên suốt Stage 1 → Stage 5 kèm kế thừa `CARRIED_FORWARD` (`IF-SPI-01`).

---

## 4. Các Phát hiện Thực tế Quan trọng Dùng Làm Căn cứ Phát triển Tiếp (V3.7 Stable & V3.8)

Quá trình chạy thực tế với `kicad-cli 10.0.8` và `pcbnew 10.0.8` đã phát hiện **4 điểm thực tiễn** mà kiểm thử giả lập (mock) trước đây không thể thấy:

### Phát hiện 1 (Ưu tiên cao cho V3.7.0 Stable) — Nhãn cột mặc định `"Refs"` của `kicad-cli 10.0.8 sch export bom`
- **Hiện tượng thực tế**: Khi chạy `kicad-cli sch export bom -o bom.csv` với tham số mặc định (giống lệnh trong `pcba_release.py` dòng 53), KiCad 10.0.8 xuất dòng tiêu đề CSV là:
  `"Refs","Value","Footprint","Qty","DNP"`
- **Xung đột hiện tại**:
  - `scripts/workflow.py` (dòng 140) kiểm tra `{'reference', 'value', 'footprint'} <= fields` nên từ chối file BOM mặc định của KiCad 10 với lỗi: `ERROR: BOM must be a nonempty CSV with Reference,Value,Footprint` (buộc người dùng phải truyền thêm `--labels "Reference,Value,Footprint,Qty,DNP"` khi xuất BOM cho Stage 1).
  - `scripts/bom_audit.py` (dòng 10) khai báo `aliases['reference'] = ['reference', 'references', 'ref', 'designator']` — cũng thiếu `'refs'`.
- **Đề xuất cho V3.7.0 Stable**: Bổ sung `'refs'` vào tập alias hợp lệ trong `workflow.py` và `bom_audit.py` *(lưu ý: sửa `workflow.py` sẽ làm đổi `validator_sha256`, nên gộp chung vào đợt cập nhật mở khóa `kicad_major: 10` của bản V3.7.0 Stable)*.

### Phát hiện 2 (Ưu tiên cao cho Router V3.8) — Độ lệch gốc lưới `bounds` do bề rộng nét vẽ `Edge.Cuts` trong `pcbnew`
- **Hiện tượng thực tế**: Trong `scripts/extract_board.py` (`_inspect_native`), `b.GetBoardEdgesBoundingBox()` của `pcbnew` trả về hộp bao **cộng thêm một nửa bề rộng nét vẽ (`stroke width / 2`)** của đường viền `Edge.Cuts`. Ví dụ khung chữ nhật `(0, 0) → (30, 20)` vẽ bằng nét `0.1 mm` cho `bounds = [-0.05, -0.05, 30.05, 20.05]` (hoặc nét `0.05 mm` cho `[-0.025, -0.025, ...]`).
- **Hệ quả**: Bộ đi dây lưới `algorithms/router.py` lấy `(bounds[0], bounds[1])` làm gốc tọa độ lưới `(x0 + i*grid, y0 + j*grid)`. Với `grid = 0.25 mm` hoặc `0.1 mm` mặc định, toàn bộ nút lưới bị lệch đi `-0.05 mm` (hoặc `-0.025 mm`), khiến các tâm pad đặt chẵn trên lưới thiết kế (`7.2 mm, 10.0 mm`) bị báo lỗi `"Pad endpoint off grid"` trừ khi giảm `grid` xuống ước số của một nửa nét vẽ (`0.05 mm` hoặc `0.025 mm`).
- **Đề xuất cho V3.8**: Căn chỉnh gốc lưới đi dây theo hệ tọa độ thiết kế `(0, 0)` (ví dụ `x0 = math.ceil(bounds[0] / grid) * grid`) thay vì neo trực tiếp vào mép ngoài nét vẽ `Edge.Cuts`, đồng thời hỗ trợ snap/stub vào tâm pad ngoài lưới.

### Phát hiện 3 (Tinh chỉnh vận hành cho V3.7.0 Stable) — Kế thừa `PYTHONSAFEPATH=1` ở `skillctl.py doctor` và 10 script cũ
- RC3 và RC4 đã xử lý tốt `PYTHONSAFEPATH=1` (`python3 -P`) cho `53 / 64` script (bao gồm toàn bộ script mới của V3.7).
- Tuy nhiên, khi biến môi trường `PYTHONSAFEPATH=1` đang bật, lệnh `python3 -P scripts/skillctl.py doctor` vẫn lỗi (`rc = 1`) vì `skillctl.py` gọi tiến trình con `scripts/doctor.py` kế thừa `PYTHONSAFEPATH=1`, mà `doctor.py` (cùng 9 script thế hệ cũ: `apply_routes.py`, `embedded_schematic_audit.py`, `functional_group_constraints.py`, `native_smoke_v361.py`, `native_smoke_v362.py`, `route_core.py`, `routing_regression_check.py`, `routing_style_extract.py`, `schematic_pcb_parity.py`) chưa chèn `Path(__file__).resolve().parent` vào `sys.path` (danh sách chi tiết tại `raw/02_safe_path_cli_audit.json`).

### Phát hiện 4 (Trải nghiệm cài đặt đa nền tảng) — Tự động dò Python hệ thống chứa `pcbnew` khi chạy từ `.venv`
- Trên Ubuntu/Linux cài gói KiCad chính thức, `pcbnew` nằm tại `/usr/lib/python3/dist-packages` của `/usr/bin/python3`. Khi chạy `bootstrap.py` tạo `.venv` cô lập, `.venv/bin/python` không thấy `pcbnew` nếu người dùng chưa đặt `PCB_AGENT_KICAD_PYTHON=/usr/bin/python3`.
- **Đề xuất**: Trong `native_worker.py` / `doctor.py`, khi `PCB_AGENT_KICAD_PYTHON` chưa được khai báo và `sys.executable` nằm trong `.venv` không có `pcbnew`, có thể bổ sung cơ chế dò tìm gợi ý (hoặc fallback có kiểm soát) tới `/usr/bin/python3` trên Linux và đường dẫn Python nhúng của KiCad trên Windows/macOS.

---

## 5. Danh mục Tệp Bằng chứng Xuất kèm

- `TEST_RESULTS_MANIFEST_SHA256.json`: Bảng băm SHA-256 toàn vẹn của mọi tệp báo cáo và fixture trong gói kết quả này.
- `raw/00_package_and_env_provenance.json`: Thông tin gói RC4, hệ điều hành, KiCad 10.0.8, `policy_stamp` và mã băm 33 catalog.
- `raw/01_static_quality.json` & `raw/01b_bootstrap_test.json`: Kết quả quét tĩnh 134 tệp Python và kiểm thử `bootstrap.py`.
- `raw/02_safe_path_cli_audit.json`: Ma trận kiểm tra `PYTHONSAFEPATH=1` trên toàn bộ 64 script CLI.
- `raw/03_unittest_summary.json` & `raw/03_unittest_verbose.txt`: Nhật ký đầy đủ và thống kê theo module của 476/476 unit tests.
- `raw/04_doctor_native_probe.json`: Kết quả `doctor.py --require-native --probe-board` trên KiCad 10.0.8.
- `raw/05_native_release_26_controls.json` & `raw/05b_native_26_controls_matrix.json`: Báo cáo gốc đầy đủ (kèm raw DRC JSON, compiled `.kicad_dru` và SHA-256) và bảng tóm tắt 26/26 ca nghiệm thu Compiler KiCad 10.0.8.
- `raw/06_compiler_probe_width.json`: Kết quả `compiler_probe_v37.py`.
- `raw/07_smoke_parity_demo_baseline.json` & `raw/07_smoke_parity_demo_candidate.json`: Đối chiếu Headless vs Native trên 2 board mẫu.
- `raw/08_smoke_parity_kicad10_complex.json` & `raw/08b_kicad10_complex_coordinate_audit.json`: Đối chiếu Headless vs Native, kiểm tra sai số tọa độ `0 nm` và courtyard exception trên board 4 lớp định dạng KiCad 10 (`version 20260206`).
- `raw/09_native_e2e_5stage_v37_release.json`: Bằng chứng chạy thực tế luồng 5 Stage V3.7 ký số Ed25519 + ERC/DRC/XML/Router + xuất 24 file chế tạo PCBA bằng `kicad-cli 10.0.8`.
- `raw/10_benchmark_v37.json`: Kết quả đo tốc độ đọc Headless và dung lượng ngữ cảnh Stage 1–5.
- `fixtures_26_controls/`: Toàn bộ 26 thư mục mẫu thử (`fixture.kicad_pcb`, `fixture.kicad_pro`, `profile.json`, `candidate.kicad_dru`) và `manifest.json` để kỹ sư đối chiếu trực tiếp.
