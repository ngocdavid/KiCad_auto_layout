# V3.8 RC4 — sửa lỗi vận hành và review

Bản vá RC3 theo báo cáo nghiệm thu KiCad 10.0.8. Giữ nguyên chức năng production và quarantine; không bổ sung BGA, importer MST hay tự động promotion. Lệnh CLI vẫn tên `layout_rc3.py` để tương thích.

## Quality

```
python -P scripts/layout_rc3.py quality work/model.json work/optimize.json -o work/quality.json
python -P scripts/layout_rc3.py signed-quality PROJECT GROUP work/model.json work/signed-candidate.json -o work/signed-quality.json
python -P scripts/layout_rc3.py signed-quality PROJECT GROUP work/model.json work/signed-optimize.json --receipt receipt.json -o work/signed-opt-quality.json
```

Dùng model review gốc; candidate riêng hoặc báo cáo optimize đều được hỗ trợ. Signed-quality tái trích xuất native và xác minh scope/receipt. Công cụ dựng lại tối đa bốn model hợp lệ, không tin screen/metrics nhúng. Quality chỉ screen, không cấp quyền import; signed-stage vẫn theo hợp đồng cũ. Fanout bỏ qua pin không LOW_SPEED hoặc không có ít nhất hai lớp via được phép; trả NO_ELIGIBLE_PINS và skipped_details nếu không còn pin, không có nghĩa đã routing xong.

## Safe Path và migration

Đã sửa cả 7 script. Policy hash không đổi; validator hash RC3 `c9c159bdae9f8c17389292a739c8744f94a998c88740a486c0295ef4699e62b1` → RC4 `7cc37fd4ba070ff0d126e37ac8ca06fbd00aeebbe5bceeb08329768e3ec8fb5c`. Ba test khóa hash được cập nhật có chủ đích. Không giả lập hash cũ.

Dự án đã ký: xác minh bằng RC3 gốc, lưu bản sao đầy đủ gồm manifest, evidence và toolchain. Chỉ sau khi người có thẩm quyền đồng ý, chạy `python scripts/workflow.py --project PROJECT reapprove-v37` trên bản sao. Lệnh lưu manifest vào `.pcb-agent-evidence/pre-v37-stable-manifest.json` rồi reset approval. Nếu archive đã tồn tại, lệnh từ chối; giữ nguyên bản lưu, tiếp tục dùng RC3 hoặc thực hiện quy trình migration được kỹ sư quản lý, không ghi đè. Tạo evidence, ký lại từ Stage 1; receipt cũ không tự động được tái sử dụng. Không cần đổi schema.

## Nghiệm thu trên Ubuntu

```
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
python3 -P scripts/doctor.py --require-native
python3 -m unittest discover -s tests -v
python3 -P examples/native_v38_rc4_qualification.py
```

Script nghiệm thu được chuyển từ file người dùng cung cấp, dùng fixture tạm và khóa Ed25519 riêng, đã bỏ các assertion mong lỗi cũ, bổ sung kiểm tra quality và fanout mới. Cần Python có cả pcbnew và cryptography; script chưa chạy native tại môi trường đóng gói. Thu thập stdout/stderr, kiểm thử native 26 ca V3.7 và lưu báo cáo; không dùng kết quả tổng hợp làm chứng nhận sản xuất.
