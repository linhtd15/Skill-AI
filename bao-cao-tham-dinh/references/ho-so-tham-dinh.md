# Hồ sơ thẩm định – danh mục, mức độ, hậu quả khi thiếu

Script `kiem_ke.py` tự nhận phần lớn các loại dưới đây theo **nội dung phần đầu văn bản** (tên loại, trích yếu, V/v),
không theo tên file. Claude kiểm tra lại các file bị xếp "Chưa xác định" và các file có thể bị xếp nhầm.

> Căn cứ thành phần hồ sơ: Luật Ban hành VBQPPL năm 2025, Nghị định 78/2025/NĐ-CP (sửa đổi bởi Nghị định 187/2025/NĐ-CP)
> và khoản 3 Điều 31 Quy chế công tác pháp chế của Bộ (Quyết định 4479/QĐ-BNNMT) – theo cách Báo cáo 35/BCTĐ-PC đã dẫn.
> Skill chưa có toàn văn các văn bản này: nếu thư viện chung có, đối chiếu lại danh mục dưới đây với điều khoản gốc.

## A. Hồ sơ của từng dự thảo (thông tư do đơn vị thuộc Bộ chủ trì, Vụ Pháp chế thẩm định)

| Mã | Thành phần | Mức | Nếu thiếu thì báo cáo thẩm định chưa làm được gì |
|---|---|---|---|
| DU_THAO | Dự thảo văn bản (kèm phụ lục) | **Bắt buộc** | Không thẩm định được → dừng |
| TO_TRINH | Dự thảo Tờ trình | **Bắt buộc** | Không đánh giá được sự cần thiết, quan điểm, quá trình xây dựng, nguồn lực; kết luận hồ sơ chưa đủ |
| TONG_HOP_Y_KIEN | Bản tổng hợp, tiếp thu, giải trình ý kiến (trong Bộ; bộ, ngành, địa phương) | **Bắt buộc** | Không kiểm tra được việc lấy ý kiến, ý kiến còn khác nhau |
| CV_DE_NGHI_TD | Văn bản đề nghị thẩm định của đơn vị chủ trì | Rất nên có | Mở đầu báo cáo thiếu số, ngày văn bản đề nghị → [CẦN BỔ SUNG]; không biết đơn vị hỏi riêng vấn đề gì |
| BANG_SO_SANH | Bản so sánh, thuyết minh | Rất nên có | Không biết điều nào mới, điều nào kế thừa |
| DANH_GIA_TTHC | Bản đánh giá TTHC, phân quyền, phân cấp, KHCN-ĐMST-CĐS, bình đẳng giới, chính sách dân tộc | Rất nên có | Mục I.5, I.6 chỉ dựa đọc dự thảo |
| BC_RA_SOAT | Báo cáo rà soát chủ trương, đường lối, VBQPPL, điều ước quốc tế | Rất nên có | Mục I.3, I.4.2 không có cơ sở đối chiếu |
| BC_TONG_KET | Báo cáo tổng kết thi hành / đánh giá tác động chính sách | Nên có | Cơ sở thực tiễn chỉ dựa vào Tờ trình |
| CV_LAY_Y_KIEN, KQ_DANG_TAI | Văn bản lấy ý kiến; kết quả đăng tải trên Cổng TTĐT | Nên có | Không kiểm tra được đối tượng, thời hạn, kết quả lấy ý kiến |
| GIAY_MOI_HOP | Giấy mời họp thẩm định | Nên có | Chú thích thời gian, thành phần cuộc họp để [CẦN BỔ SUNG] |
| BIEN_BAN_HOP | Biên bản / ý kiến tại cuộc họp thẩm định (hoặc ghi chép của chuyên viên) | Rất nên có nếu đã họp | Báo cáo chỉ phản ánh ý kiến của Vụ, không phản ánh ý kiến đại biểu |
| VB_CAN_CU | Văn bản căn cứ, văn bản khung của Bộ (ví dụ Quyết định 1805/QĐ-BNNMT), văn bản bị thay thế | Rất nên có | Ý về căn cứ, thẩm quyền, thống nhất chỉ dựa hiểu biết chung → mức tin cậy thấp |
| BCTD_MAU | Báo cáo thẩm định Vụ đã ban hành cho dự thảo tương tự | Nên có | Dùng văn phong, quan điểm mặc định của skill |
| QD_SOAN_THAO, Y_KIEN_DANG_UY | Quyết định thành lập Tổ soạn thảo; ý kiến cấp ủy | Tùy chọn | Không kiểm tra được các bước này |

### Nghị định, quyết định của Thủ tướng, luật do Bộ chủ trì
Thẩm định chính thức do Bộ Tư pháp thực hiện; Vụ Pháp chế thường kiểm tra hồ sơ, cho ý kiến trước khi trình Bộ gửi thẩm định.
Danh mục hồ sơ tương tự (thêm: báo cáo đánh giá tác động chính sách nếu có lập đề nghị; ý kiến của các bộ, ngành bắt buộc).
**Hỏi người dùng** văn bản đầu ra là gì (báo cáo thẩm định / ý kiến pháp chế / phiếu kiểm tra hồ sơ), ai ký, gửi ai, rồi đổi
`ten_loai`, `ky_hieu`, `kinh_gui`, `ky` trong `tham-dinh.json`. Bố cục 7 nhóm nội dung vẫn dùng được.

## B. Thư viện chung (chuẩn bị một lần)

Thư mục gợi ý: `D:\Claude Code\bao-cao-tham-dinh\thu-vien-chung\`, truyền bằng `--them`.

| Tài liệu | Vì sao |
|---|---|
| Luật Ban hành VBQPPL năm 2025 (bản hợp nhất mới nhất), Nghị định 78/2025/NĐ-CP và văn bản sửa đổi | Căn cứ nội dung thẩm định, thành phần hồ sơ, hiệu lực, kỹ thuật trình bày |
| Quy chế công tác pháp chế của Bộ (QĐ 4479/QĐ-BNNMT) | Trình tự, hồ sơ, thời hạn thẩm định trong Bộ |
| Nghị định chức năng, nhiệm vụ của Bộ (hiện hành) | Kiểm tra nhiệm vụ giao cho đơn vị thuộc Bộ |
| Nghị định 30/2020/NĐ-CP và Thông tư hướng dẫn kỹ thuật trình bày VBQPPL | Mục I.7 |
| Các báo cáo thẩm định Vụ đã ban hành | Văn phong, quan điểm đã thống nhất (ví dụ 35/BCTĐ-PC) |
| Văn bản khung chuyên ngành hay gặp (ví dụ QĐ 1805/QĐ-BNNMT, QĐ 2439/QĐ-TTg cho dự thảo về dữ liệu) | Đối chiếu tính thống nhất |

## C. Trình bày cho người dùng ở Bước 1

1. **Dự thảo dùng để thẩm định**: tên file, bố cục; nếu có nhiều bản khác nội dung → **hỏi** bản nào là bản gửi thẩm định (nêu khác ở đâu).
2. **Đã có** (gộp file trùng, nêu file cần OCR).
3. **Còn thiếu**: mỗi dòng kèm "nếu thiếu thì chưa làm được gì". Gộp "Tùy chọn" vào một dòng.
4. **Đối chiếu chéo tự động**: chỉ nêu những điểm Claude đã mở file xác minh là thật (ngày văn bản khác nhau, số liệu ý kiến lệch, tên gọi khác nhau...).
5. **Câu hỏi**: bổ sung rồi chạy lại, hay làm tiếp; cuộc họp thẩm định đã họp chưa, có ghi chép ý kiến không; kính gửi/người ký nếu khác mặc định.

Không bao giờ ghi trong báo cáo "hồ sơ chưa có X" khi kiểm kê thấy X – `xuat_word.py` sẽ chặn.
