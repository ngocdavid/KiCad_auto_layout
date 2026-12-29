# Hướng dẫn V3.8 RC3

RC3 kế thừa V3.7.0 production và các bản sửa RC2. Chỉ chạy thuật toán mới trên bản sao thử nghiệm, không thay đổi phê duyệt, không xóa marker quarantine.

1. Giải nén ZIP, chạy `python scripts/bootstrap.py`, `python scripts/doctor.py --require-native`, `python -m unittest discover -s tests -v`.
2. Chạy `python -P scripts/layout_rc3.py optimize examples/layout_v38_demo/reviewed_model.json --attempts 4 -o work/optimize.json` để thử thứ tự routing và congestion.
3. Với PCB thật, dùng `scripts/layout_v38.py geometry`, `review-template`, `prepare` theo hướng dẫn RC1. Điền thông số kỹ thuật thực tế, không dùng profile tổng hợp làm mặc định.
4. Với project đã ký Stage 1 và 2, dùng `scripts/layout_rc3.py signed-plan PROJECT GROUP work/model.json -o work/candidate.json`. Chỉ nhóm GENERAL_GPIO được phê duyệt và net hai đầu chưa routing được hỗ trợ. Các nhóm trước cần receipt do người có thẩm quyền ký ngoài Agent. Xem hướng dẫn chi tiết `V38_RC3_GUIDE.md`.
5. `signed-verify` kiểm tra độc lập. `signed-stage` mặc định dry-run; `--execute` chỉ ghi thư mục cách ly mới, chạy DRC trước/sau. Không promote tự động.
6. `quality`, `tree`, `native-tree`, `auto-fanout`, `signed-optimize` là các công cụ phân tích/preview, không phải approval. Cây nhiều terminal và fanout chưa có importer. Tham khảo hợp đồng lệnh trong `V38_RC3_GUIDE.md`.

Nghiệm thu native RC3 cần chạy trên máy có KiCad. Kiểm thử Python và benchmark tổng hợp không thay thế native hoặc kiểm tra SI/PI. Giữ bản gốc và toàn bộ evidence đã ký.
