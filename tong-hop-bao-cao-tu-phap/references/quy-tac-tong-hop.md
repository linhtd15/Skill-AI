# Quy tắc nghiệp vụ khi tổng hợp

Rút ra từ việc đối chiếu báo cáo 3 Cục (Chăn nuôi và Thú y, Thủy sản và Kiểm ngư, Môi trường) với báo cáo Bộ năm 2026. Bổ sung khi người dùng đưa thêm quy tắc (file `04-quy-tac.docx` hoặc dặn trực tiếp).

## 1. Chọn văn bản để đọc

- Mỗi thư mục con = một lần nộp của một đơn vị. Tên thư mục thường dạng `<số VB>_<loại>_<mã đơn vị>_<phòng>` (ví dụ `4680_MT_CSPC`).
- Một đơn vị gửi nhiều bản (bản Word nháp + bản PDF ký số): **chỉ dùng bản ký số**. Bản nháp có thể khác nội dung; không trộn. Script đã chọn sẵn (`vai_tro: chinh`), Claude kiểm lại nếu thấy lạ (ví dụ bản ký số là phụ lục).
- File 0 byte, file tạm `~$…` bị bỏ qua và được ghi vào bảng theo dõi.
- Trang PDF không có lớp chữ (bản scan) được cảnh báo. Đọc ảnh trang bằng công cụ Read; số liệu từ trang này ghi `diem_kiem_tra` mức trung bình "số liệu đọc từ bản scan, cần đối chiếu".
- Đơn vị có thể đánh số văn bản bằng dấu đóng sau khi ký: "Số: /MT-CSPC" với số "4680" nằm ở dòng khác. Script đã xử lý; nếu `so` vẫn trống, đọc tên thư mục.

## 2. Biểu thống kê (Thông tư 17/2025/TT-BTP)

Script đọc biểu Excel tự động (nhãn cột trong `kiem-ke.json`). Biểu PDF thì Claude đọc và ghi `nhap_tay_bieu`.

**Biểu 18d/TP/PC – người làm công tác pháp chế:** (1) số đơn vị đã có tổ chức pháp chế; (2) chưa có tổ chức nhưng có bộ phận pháp chế; (3) chưa có tổ chức/bộ phận nhưng cử người kiêm nhiệm; (4) **Tổng số người**; (5) chuyên trách; (6) kiêm nhiệm; (7) chuyên môn luật – đại học; (8) luật – sau đại học; (9) chuyên môn khác; (10) dưới 5 năm; (11) từ 5 năm; (12) chuyên viên pháp chế; (13) pháp chế viên; (14) pháp chế viên chính; (15) pháp chế viên cao cấp; (16) ghi chú.
Ràng buộc: (4) = (5)+(6) = (7)+(8)+(9) = (10)+(11).

**Biểu 12d/TP/GĐTP – vụ việc giám định tư pháp:** (1) tổng số; (2)–(6) kỹ thuật hình sự; (7)–(11) pháp y; (12) pháp y tâm thần; (13) tài chính; (14) ngân hàng; (15) xây dựng; (16) văn hóa; (17) **nông nghiệp và môi trường**; (18) KH&CN; (19) công thương; (20) khác. Dòng: Tổng số; do cơ quan tiến hành tố tụng trưng cầu; do người yêu cầu giám định yêu cầu; do tổ chức, cá nhân khác.
Ràng buộc: (1) = (2)+(7)+(12)+…+(20); dòng Tổng = tổng các dòng.

**Biểu 04d/TP/PBGDPL:** (1) số báo cáo viên; (2) số người thực hiện PBPL; (3)/(4) số cuộc/lượt người PBGDPL trực tiếp, trực tuyến; (5)/(6) trong đó trực tuyến; (7)/(8) cuộc thi/lượt dự thi; (9)–(11) tài liệu; (12)/(13) chính sách phải/đã truyền thông; (14)/(15) dự thảo VBQPPL phải/đã truyền thông; (16) tổng kinh phí; (17) NSNN thường xuyên; (18) NSNN theo chương trình, đề án; (19) nguồn hỗ trợ khác.
Ràng buộc: (16) = (17)+(18)+(19); (5) ≤ (3); (6) ≤ (4).

Đối chiếu **lời văn với biểu**: số giám định trong báo cáo = cột (1) biểu 12d; số hội nghị PBGDPL ≈ cột (3) biểu 04d; mô tả tổ chức pháp chế khớp cột (1)–(3) biểu 18d. Lệch thì ghi `diem_kiem_tra` loại `khong_khop`.

## 3. Danh mục văn bản quy phạm pháp luật

- Chỉ đưa văn bản QPPL: Luật, Nghị quyết QH/UBTVQH, Nghị định, Nghị quyết CP (QPPL), Quyết định TTg (QPPL, có năm trong số hiệu, ví dụ `13/2026/QĐ-TTg`), Thông tư.
- **Không đưa**: quyết định TTg cá biệt (`779/QĐ-TTg` phê duyệt kế hoạch quốc gia), nghị quyết cá biệt (`324/NQ-CP`), văn bản hợp nhất, quy chuẩn kỹ thuật. Ví dụ năm 2026: Cục Chăn nuôi và Thú y báo cáo Quyết định 779/QĐ-TTg, báo cáo Bộ không đưa vào danh mục. Như vậy là đúng.
- Nghị quyết 17/2026/NQ-CP và 66.19/2026/NQ-CP (cắt giảm thủ tục) do nhiều Cục cùng báo cáo "phối hợp": ghi một lần, `don_vi` là Vụ Pháp chế hoặc để trống.
- Số hiệu QPPL luôn có năm. Đơn vị ghi `246/NĐ-CP`, `66.19/NQ-CP`: script báo; khi lập danh mục ghi đúng dạng đầy đủ.
- Ngày ban hành lệch giữa các nguồn: script báo mức cao. **Không tự chọn một ngày**; ghi ngày theo báo cáo đơn vị chủ trì, tô vàng trong báo cáo Bộ.

## 4. Số liệu

- Cộng số liệu nhiều đơn vị chỉ khi chỉ tiêu **không trùng lặp** (số vụ giám định, số quyết định xử phạt, số người pháp chế). Không cộng số văn bản "chủ trì + phối hợp" (trùng).
- Số liệu tổng của Bộ (tổng thông tư ban hành, tổng phản ánh kiến nghị, tổng văn bản hợp nhất) là số **Vụ Pháp chế theo dõi**, thường lớn hơn tổng các đơn vị đã nộp. Không thay bằng tổng các đơn vị. Để `[CẦN BỔ SUNG: … – số liệu Vụ Pháp chế]`, và ghi tổng từ đơn vị vào chú thích `(các đơn vị đã báo cáo: …)` nếu hữu ích.
- Đơn vị ghi số theo kỳ khác (ví dụ "9 tháng đầu năm", "đến 31/10") thì ghi rõ kỳ trong báo cáo Bộ.
- Năm 2026 báo cáo Bộ ghi giám định lĩnh vực môi trường 08 vụ, trong khi biểu 12d của Cục Môi trường ghi 35 vụ. Lệch kiểu này luôn ghi điểm kiểm tra mức cao; không tự quyết số nào đúng.
- Mọi tổng và tỉ lệ trong báo cáo đơn vị ghi vào `phep_tinh` để script tính lại.

## 5. Đánh giá, kiến nghị

- Khó khăn chung (thiếu kinh phí, thiếu nhân lực, kiêm nhiệm) của nhiều đơn vị: gộp thành một ý, nêu "một số đơn vị".
- Vướng mắc cụ thể có căn cứ pháp lý (ví dụ Thông tư 21/2026/TT-BNNMT không còn quy định "người giám định tư pháp theo vụ việc") là thông tin quý: giữ, kèm số hiệu điều khoản và ghi chú "kiểm tra văn bản hiện hành".
- Kiến nghị đơn vị gửi Vụ (định hướng sửa Thông tư 48/2012, phân bổ kinh phí nội bộ) thuộc nội bộ Bộ: không đưa vào phần III gửi Bộ Tư pháp; liệt kê cho chuyên viên ở cuối câu trả lời.

## 6. Lỗi thường gặp trong báo cáo đơn vị (để chủ động soát)

- Tổng không khớp các thành phần (TSKN 2026: 89 quyết định xử phạt trong khi Vùng I 97 + Vùng V 44 = 141).
- Số đếm đối tượng không khớp số quyết định (MT 2026: 05 quyết định nhưng chỉ kể 02 + 02 chủ cơ sở).
- Biểu bỏ trống cột Tổng; các nhóm cột không bằng nhau (CNTY 2026, biểu 18d).
- Biểu ký ở địa danh khác hoặc người ký khác lãnh đạo đơn vị: có thể là biểu của đơn vị trực thuộc, không phải của cả Cục.
- Mục có tiêu đề nhưng không có số liệu ("Cục thực hiện nhiệm vụ theo chức năng…"): ghi `trang_thai: "co"` nhưng thêm điểm kiểm tra mức trung bình "không có số liệu".
- Lời văn mâu thuẫn với biểu (CNTY: báo cáo nói "không xác định số lượng" người làm pháp chế, biểu ghi 55 kiêm nhiệm).
- Đơn vị được báo cáo Bộ năm trước xếp vào nhóm "có tổ chức pháp chế" nhưng biểu 18d đánh dấu cột (2) "chưa có tổ chức pháp chế": nêu để Vụ rà lại.
