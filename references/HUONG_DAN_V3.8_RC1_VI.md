# KiCad Auto Layout V3.8 RC1 — Safe Layout Automation

## 1. Phạm vi
Đây là bản thử nghiệm bổ sung trên nền V3.7.0. Router cũ, 457 tiêu chí, 25 nhóm xung đột, compiler KiCad 8/9/10 và signed five-stage workflow V3.7 giữ nguyên. Module V3.8 được cách ly khỏi validator V3.7; không sử dụng báo cáo preview làm evidence được chấp nhận hoặc tự động đưa candidate vào thiết kế sản xuất. Không tự reset approval nếu đang dùng V3.7; kiểm tra bình thường.

## 2. Chức năng mới
- Tính biên hình chữ nhật theo tâm nét Edge.Cuts, không neo lưới theo bbox cộng stroke. Lưới tọa độ tuyệt đối (nm), stub 45° nối chính xác pad ngoài lưới.
- A* nhiều lớp cho net LOW_SPEED hai đầu SMD, chưa có copper. Phân biệt lớp vật lý, lớp đi dây, lớp cho phép chuyển via. Kiểm tra via qua mọi lớp vật lý; palette, drill, annular ring, aspect ratio khai báo từ kỹ sư. Chi phí đường dài, góc đổi hướng và via; search có giới hạn; không sửa copper hiện hữu.
- Kiểm tra độc lập đường đi và graph: độ rộng, clearance bảo thủ, góc, endpoint, via span/drill, kết nối graph. Không thay native DRC hoặc mô phỏng SI/PI.
- Đọc native tâm pad (cả B.Cu), bbox bảo thủ, hole và track/via thường. Chưa có xác minh chính xác polygon/courtyard và custom padstack. Headless V3.7 vẫn không là đầu vào router. Nếu có zone/keepout, arc, custom padstack, cutout hoặc geometry chưa mô hình hóa, chặn luồng thử nghiệm.
- Fanout QFP/QFN theo pin và hướng thoát khai báo, chỉ preview đoạn thoát và via; chưa nối tới đích, chưa BGA.
- Transaction cách ly: kiểm tra lại geometry/hash, copy tệp thiết kế cần thiết, native DRC baseline/candidate, append copper trong bản sao, bảo toàn UUID/fingerprint; không copy phê duyệt. Marker REJECTED_CANDIDATE.txt luôn tồn tại, kể cả khi DRC sạch.
- Adapter Freerouting chạy JAR đã xác minh hash, DSN -> SES mới trong thư mục tạm; không tự nhập SES. Scope audit add-only; không suy diễn compliance của backend.

## 3. Chạy ví dụ (synthetic)
Từ thư mục Skill:
```bash
python -P scripts/layout_v38.py plan examples/layout_v38_demo/reviewed_model.json -o review/demo-v38.json
python -P scripts/layout_v38.py verify examples/layout_v38_demo/reviewed_model.json review/demo-v38.json -o review/demo-check.json
python -P scripts/layout_v38.py fanout examples/layout_v38_demo/reviewed_model.json examples/layout_v38_demo/fanout_request.json -o review/demo-fanout.json
python -m unittest discover -s tests -p test_layout_v38.py -v
```
Luôn dùng tên báo cáo mới. Mọi số liệu của fixture là giả lập, không dùng làm thông số thiết kế thực.

## 4. Thực nghiệm PCB thật
Chỉ làm trên bản sao dự án đã sao lưu. Dùng Stage 1/2, routing plan, style và constraint đã được người phụ trách kiểm tra theo V3.7; hiện RC1 chưa tự xác thực đầy đủ các khóa group/predecessor theo signed plan, nên không dùng để hoàn tất Stage 3 sản xuất.
```bash
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
python scripts/doctor.py --require-native
python -P scripts/layout_v38.py geometry PROJECT/board.kicad_pcb -o work/native.json
python -P scripts/layout_v38.py review-template work/native.json -o work/review.json
```
Điền review.json bằng thông tin thật: reviewer/rationale/rules_source, chọn net LOW_SPEED hai đầu SMD, routing_layers, via_allowed_layers, net_reviews, rules (grid, width, clearance, edge clearance, diameter, drill, min_annular, min_drill, aspect ratio, palette) và extra_obstacles nếu cần. Xác minh không có geometry chưa mô hình hóa; chỉ sau review mới đặt geometry_reviewed=true. Không chọn net RF/DDR/HS/HV/power hoặc net đã đi dây một phần. Không sửa/xóa obstacle native.
```bash
python -P scripts/layout_v38.py prepare work/native.json work/review.json -o work/model.json
python -P scripts/layout_v38.py plan work/model.json -o work/candidate.json
python -P scripts/layout_v38.py verify work/model.json work/candidate.json -o work/check.json
python -P scripts/layout_v38.py stage PROJECT PROJECT_EXPERIMENT work/model.json work/candidate.json -o work/dry-run.json
```
Chỉ khi kỹ sư cho phép thực nghiệm native, thêm `--execute --kicad-cli /usr/bin/kicad-cli` và dùng tên báo cáo mới. Bản sao phải là thư mục mới độc lập, không nằm trong project. Không xóa marker quarantine hoặc copy candidate sang production để vượt gate. Gửi native log/raw DRC để nghiệm thu phiên bản kế tiếp.

## 5. Giới hạn và kiểm thử
Chưa chạy pcbnew/KiCad CLI trong môi trường phát triển hiện tại. Kiểm thử parser, A*, graph, append S-expression numeric/named nets và transaction mock không thay thế native. Chưa nghiệm thu writer trên file KiCad thật. Chưa giải chính xác padstack phức tạp, courtyard hay zone; chưa BGA, negotiated congestion nhiều nhóm, SES import, signed Stage 2/3 automation, native benchmark thực. Xem V38_SAFE_LAYOUT_GUIDE.md, VALIDATION_V38_RC1.txt và benchmark synthetic đi kèm. V3.7 vẫn là đường dùng sản xuất; V3.8 RC1 dành cho đánh giá và thử nghiệm an toàn.
