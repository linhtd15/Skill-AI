# Lỗi đã gặp (đọc trước Bước 4)

Rút ra từ lần làm Kế hoạch triển khai QĐ 1949/QĐ-TTg (12/2026). Mỗi dòng: lỗi → cách tránh.

## Nội dung
1. Dẫn căn cứ nhiệm vụ "ban hành Kế hoạch" vào **điểm giao bộ chủ trì** (điểm a – Bộ Tư pháp) thay vì điểm giao các bộ (điểm đ) →
   với mỗi dòng Phụ lục, mở lại đúng điểm/mục và kiểm tra chủ thể được giao là "bộ, cơ quan ngang bộ"/"các bộ".
2. Mốc vênh giữa văn bản gốc và hướng dẫn (dữ liệu TTHC, phản ánh kiến nghị: Quý II vs Quý IV) → không tự chọn; hỏi; ghi lựa chọn và vị trí hai bên vào phiếu rà soát, Tờ trình.
3. Hướng dẫn tách một nhiệm vụ của gốc thành hai (các bộ "thường xuyên" + bộ khác "Quý IV") → viết nhiệm vụ của Bộ gộp: "hoàn thành tồn đọng <mốc gốc>, sau đó thường xuyên".
4. Kỳ báo cáo quý có thể rơi ngay tháng hiện tại (15/12) → luôn tính kỳ gần nhất so với hôm nay và nêu là mốc gấp.
5. Kế hoạch bộ chủ trì có lỗi chính tả ("pháp pháp", "cạnh ranh", "duy luận", "thưởng xuyên") → không chép nguyên câu; viết lại.
6. Phạm vi "chỉ nhiệm vụ giao các bộ" làm sót dữ liệu chuyên ngành của Bộ → vẫn để dòng nhóm "dữ liệu chuyên ngành khác" trong biểu mẫu và ghi lưu ý trong phiếu.
7. Tên đơn vị, số nghị định chức năng nhiệm vụ của Bộ lấy từ hiểu biết của Claude (có mốc thời gian) → luôn đưa vào phiếu "cần kiểm tra".

## Thể thức
8. Tên cơ quan ban hành (Bộ) in đậm chỉ dòng 2 → cả hai dòng phải in đậm; chỉ khi có cơ quan chủ quản (Tờ trình của Vụ) thì dòng trên mới chữ thường.
9. Đầu Kế hoạch xếp chồng tên cơ quan và quốc hiệu → dùng khối `tieu_de` không `so`/`ngay` (2 cột).
10. Tiêu đề dài tự ngắt để lại một từ lẻ ("Chính phủ") → tự ngắt dòng trong `dong` ở chỗ hợp nghĩa, mỗi dòng ≤ ~60 ký tự.
11. Tên cơ quan chủ quản dài ở Tờ trình bị xuống dòng → `co_chu_quan: 12`, `rong_trai` 7–7,5 cm. Script đặt lề ô bảng đầu 0,1 cm
    và tự hạ quốc hiệu xuống cỡ 12 khi cột phải < 9,5 cm (NĐ 30 cho phép 12–13); với lề ô mặc định 0,19 cm cả hai cột đều xuống dòng.

## Excel
12. Dòng chữ dài bị cắt khi in → script tự ước lượng chiều cao; vẫn xem ảnh `_kiem-tra`.
13. Sheet hướng dẫn kẻ bảng ví dụ theo chiều ngang làm tràn nhiều trang → ví dụ để dạng dọc (Cột | Ví dụ) – script đã làm vậy.

## Môi trường (Windows của người dùng)
14. `pdftotext`/in ra console bị lỗi font tiếng Việt (cp1252) → luôn đọc từ `.txt` UTF-8 do `doc_nguon.py` ghi; đặt `PYTHONIOENCODING=utf-8`.
15. PDF văn bản gốc là bản scan (18 trang, gần như không có chữ) và máy không có OCR → đọc ảnh trang bằng Read; với bảng phụ lục, đọc kỹ từng dòng.
16. `python -I` không thấy `openpyxl` (cài ở thư mục người dùng) → chạy script không kèm `-I`.
17. Máy không có LibreOffice → `kiem_tra_hien_thi.py` dùng Word/Excel qua PowerShell COM.
18. `python-docx`: gộp ô khi ô không còn đoạn văn gây lỗi IndexError → script giữ đoạn mặc định, dọn sau (`_don_dep`).
