# Prompt bổ sung V3.8.0 Stable (kế thừa bộ prompt V3.7/RC1)

## P0 — Signed group
Sử dụng KiCad Auto Layout V3.8.0 Stable ở chế độ thử nghiệm. Đọc CURRENT_POLICY và V38_STABLE_GUIDE. Xác minh Stage 1–2 và khóa tin cậy, trích xuất native geometry mới, chuẩn bị model bằng review do kỹ sư xác nhận. Chạy signed-plan, signed-verify cho đúng group GENERAL_GPIO; nếu có predecessor, yêu cầu receipt hợp lệ, không tự ký. Không sửa bản gốc hoặc evidence. Nếu được yêu cầu, chạy signed-stage trên bản sao độc lập và giữ quarantine. Tổng hợp blocker, native DRC và giới hạn.

## P1 — Tối ưu
Chạy optimize hoặc signed-optimize với tối đa 4 thứ tự, so sánh chỉ số quality/signed-quality và thời gian với baseline. Chỉ xếp hạng candidate vượt geometry screen. Không coi preview là đường mạch đã nghiệm thu; không tự chọn constraints hoặc thay đổi nhóm đã khóa.

## P1 — Multi-terminal và fanout
Chạy tree/native-tree hoặc auto-fanout trên phạm vi đã review. Báo đầy đủ terminal, pin bỏ qua, branch không tìm được đường, số via và phạm vi geometry hỗ trợ. Không import preview, không tạo phê duyệt, không tự suy diễn BGA/DDR/differential routing.

## Nghiệm thu
Chạy full unit tests và native RC4 trên KiCad thực tế. Kiểm tra chữ ký sai, source stale, predecessor lock, clearance, width, via full stack, DRC âm/dương, bản gốc bất biến và quarantine. Xuất log/JSON, phân biệt mock, synthetic và native. Không mở khóa production.
