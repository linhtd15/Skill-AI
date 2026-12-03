# Lỗi đã gặp – không lặp lại

Rút ra khi rà soát bản thử `Output_BaoCaoThamDinh_ThongTu_CSDLTK.docx` (12/2026) đối chiếu với hồ sơ thật và Báo cáo 35/BCTĐ-PC.
Thêm dòng mới khi người dùng chỉ ra lỗi khác.

| # | Lỗi | Hậu quả | Cách skill phòng tránh |
|---|---|---|---|
| 1 | Báo cáo ghi hồ sơ "chưa thấy" Tờ trình, báo cáo đánh giá, bản tổng hợp ý kiến, báo cáo rà soát – trong khi thư mục hồ sơ có đủ | Kết luận "hồ sơ chưa đủ" sai; đơn vị soạn thảo bác bỏ toàn bộ báo cáo | Kiểm kê bằng script trước khi viết; `xuat_word.py` chặn câu "chưa có X" khi X có trong kiểm kê |
| 2 | Ghi "có trong hồ sơ, đã đọc" các văn bản không có trong thư mục (QĐ 1805, QĐ 5445) | Mất tin cậy; không truy được nguồn | Danh mục "đã có" chỉ lấy từ kiểm kê; văn bản ngoài hồ sơ → mức tin cậy thấp, script cảnh báo số hiệu lạ |
| 3 | Sai bố cục: "Báo cáo của chuyên gia thẩm định độc lập", "Kính gửi: Lãnh đạo Bộ", dấu (*), mã TĐ-xx, 12 tiêu chí tự đặt trong văn bản trình ký | Không đúng mẫu của Vụ; phải viết lại | Báo cáo trình ký theo bố cục 35/BCTĐ-PC (I. 7 nhóm chung – II. cụ thể – III. kết luận); mã, mức tin cậy, phản biện chuyển sang **phiếu nội bộ** |
| 4 | Không phát hiện hai bản dự thảo cùng tên "v1.19" khác nội dung (bản ngoài thiếu ngày ban hành NĐ 194/2025, 278/2025, 139/2026) | Thẩm định nhầm bản | Script so sánh mọi bản dự thảo, hỏi người dùng bản gửi thẩm định |
| 5 | Không đối chiếu số liệu giữa các tài liệu: Tờ trình "20 đơn vị, 87 ý kiến" và "40 cơ quan, 104 ý kiến"; Bản tổng hợp 7.2 "17 đơn vị, 84 ý kiến"; 7.1 "86 ý kiến của 22 cơ quan" rồi "86 ý kiến của 18 cơ quan"; CV 2447 "35 văn bản góp ý"; Báo cáo rà soát "33 cơ quan, 93 ý kiến" | Bỏ sót lỗi hồ sơ ở mục I.7.b / II.1 | Script liệt kê mọi câu có số lượng ý kiến; Claude so và nêu trong II.1 |
| 6 | Không phát hiện ngày ban hành khác nhau của cùng văn bản (NĐ 165/2025: hồ sơ ghi 30/6/2025, Báo cáo 35/BCTĐ-PC ghi 24/6/2025) và chuỗi sửa đổi khác nhau (NĐ 165/2025 "sửa đổi bởi 278/2025 và 356/2025" ở dự thảo, chỉ "278/2025" ở các báo cáo) | Căn cứ ban hành sai mà không biết bên nào đúng | Script đối chiếu chéo; Claude nêu đề nghị "rà soát, thống nhất", **không tự khẳng định ngày đúng** nếu không có văn bản gốc |
| 7 | Bỏ sót lỗi chép từ văn bản khác trong Tờ trình ("cơ chế chia sẻ dữ liệu về chăn nuôi và thú y" trong dự thảo về thống kê), lỗi gõ ("Cục Cục", "Thủtướng", "ơ quan") | Hồ sơ trình Bộ trưởng có lỗi | Đọc Tờ trình toàn văn; tìm tên lĩnh vực không liên quan; script kiểm lặp từ |
| 8 | Kết luận về thủ tục hành chính quá mức (coi thời hạn xử lý nội bộ giữa các đơn vị là TTHC) | Đề nghị sai | Phân biệt thủ tục nội bộ với TTHC (xem `noi-dung-tham-dinh.md` mục 5) |
| 9 | Báo cáo mẫu 35/BCTĐ-PC có lỗi gõ: "Từ điện dữ liệu", "chủ chương" | Lặp lại lỗi khi chép văn phong | Có trong danh sách lỗi hay gặp của script |
| 10 | Nêu ý thuộc nhiều nhóm ở nhiều chỗ (căn cứ nêu ở I.4, II.1.2 và phụ lục) | Báo cáo dài, lặp | Phần chung nêu nguyên tắc; phần cụ thể liệt kê (i), (ii)…; không lặp nguyên văn |
