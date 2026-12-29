# Hướng dẫn V3.8.0 Stable

V3.8.0 kế thừa nguyên mã thực thi RC4 đã nghiệm thu; workflow production giữ schema V3.7 và validator RC4. Chỉ chạy thuật toán mới trên bản sao thử nghiệm, không thay đổi phê duyệt, không xóa marker quarantine.

1. Giải nén ZIP, chạy `python scripts/bootstrap.py`, `python scripts/doctor.py --require-native`, `python -m unittest discover -s tests -v`.
2. Chạy `python -P scripts/layout_rc3.py optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o work/optimize.json` để thử thứ tự routing và congestion.
3. Với PCB thật, dùng `scripts/layout_v38.py geometry`, `review-template`, `prepare` theo `V38_STABLE_GUIDE.md`. Điền thông số kỹ thuật thực tế, không dùng profile tổng hợp làm mặc định.
4. Với project đã ký Stage 1 và 2, dùng `scripts/layout_rc3.py signed-plan PROJECT GROUP work/model.json -o work/candidate.json`. Chỉ nhóm GENERAL_GPIO được phê duyệt và net hai đầu chưa routing được hỗ trợ. Các nhóm trước cần receipt do người có thẩm quyền ký ngoài Agent. Xem hướng dẫn chi tiết `V38_STABLE_GUIDE.md`.
5. `signed-verify` kiểm tra độc lập. `signed-stage` mặc định dry-run; `--execute` chỉ ghi thư mục cách ly mới, chạy DRC trước/sau. Không promote tự động.
6. `quality`, `tree`, `native-tree`, `auto-fanout`, `signed-optimize` là các công cụ phân tích/preview, không phải approval. Cây nhiều terminal và fanout chưa có importer. Tham khảo hợp đồng lệnh trong `V38_STABLE_GUIDE.md`.

RC4 đã được báo cáo nghiệm thu native trên KiCad 10.0.8; cần chạy lại trên toolchain và dự án thực tế. Kiểm thử Python và benchmark tổng hợp không thay thế native hoặc kiểm tra SI/PI. Giữ bản gốc và toàn bộ evidence đã ký.

## Quality, migration và nghiệm thu


```
python -P scripts/layout_rc3.py quality work/model.json work/optimize.json -o work/quality.json
python -P scripts/layout_rc3.py signed-quality PROJECT GROUP work/model.json work/signed-candidate.json -o work/signed-quality.json
python -P scripts/layout_rc3.py signed-quality PROJECT GROUP work/model.json work/signed-optimize.json --receipt receipt.json -o work/signed-opt-quality.json
```

Dùng model review gốc; candidate riêng hoặc báo cáo optimize đều được hỗ trợ. Signed-quality tái trích xuất native và xác minh scope/receipt. Công cụ dựng lại tối đa bốn model hợp lệ, không tin screen/metrics nhúng. Quality chỉ screen, không cấp quyền import; signed-stage vẫn theo hợp đồng cũ. Fanout bỏ qua pin không LOW_SPEED hoặc không có ít nhất hai lớp via được phép; trả NO_ELIGIBLE_PINS và skipped_details nếu không còn pin, không có nghĩa đã routing xong.

## Safe Path và migration

Đã sửa cả 7 script. Policy hash không đổi; validator hash RC3 `c9c159bdae9f8c17389292a739c8744f94a998c88740a486c0295ef4699e62b1` → RC4 `7cc37fd4ba070ff0d126e37ac8ca06fbd00aeebbe5bceeb08329768e3ec8fb5c`. Ba test khóa hash được cập nhật có chủ đích. Không giả lập hash cũ.

Dự án đã ký theo validator trước RC4: xác minh bằng bộ Skill gốc, lưu bản sao đầy đủ gồm manifest, evidence và toolchain. Chỉ sau khi người có thẩm quyền đồng ý, chạy `python scripts/workflow.py --project PROJECT reapprove-v37` trên bản sao. Lệnh lưu manifest vào `.pcb-agent-evidence/pre-v37-stable-manifest.json` rồi reset approval. Nếu archive đã tồn tại, lệnh từ chối; giữ nguyên bản lưu, tiếp tục dùng RC3 hoặc thực hiện quy trình migration được kỹ sư quản lý, không ghi đè. Tạo evidence, ký lại từ Stage 1; receipt cũ không tự động được tái sử dụng. Không cần đổi schema.

## Nghiệm thu trên Ubuntu

```
export PCB_AGENT_KICAD_PYTHON=/usr/bin/python3
python3 -P scripts/doctor.py --require-native
python3 -m unittest discover -s tests -v
python3 -P examples/native_v38_rc4_qualification.py
```

Script nghiệm thu được chuyển từ file người dùng cung cấp, dùng fixture tạm và khóa Ed25519 riêng, đã bỏ các assertion mong lỗi cũ, bổ sung kiểm tra quality và fanout mới. Cần Python có cả pcbnew và cryptography; RC4 đã được người dùng báo cáo chạy native thành công; bản đóng gói Stable giữ nguyên mã thực thi. Thu thập stdout/stderr, kiểm thử native 26 ca V3.7 và lưu báo cáo; không dùng kết quả tổng hợp làm chứng nhận sản xuất.

Dự án RC4 còn hiệu lực không cần reset chỉ vì cài Stable. Không dùng pseudo-TTY để ký dự án thật; chỉ dùng cho fixture kiểm thử độc lập.
