# Danh mục dữ liệu cần cho một lần góp ý

Bảng này là nguồn của báo cáo "kiểm kê dữ liệu" mà skill đưa cho người dùng **trước khi** góp ý.
Script `kiem_ke.py` tự nhận biết phần lớn các loại dưới đây; Claude bổ sung những gì script không thấy
(ví dụ: luật chuyên ngành có liên quan nhưng không nằm trong phần căn cứ của dự thảo).

## A. Hồ sơ của từng vụ việc

| Mã | Dữ liệu | Mức | Lấy ở đâu | Nếu thiếu thì bản góp ý không làm được gì |
|---|---|---|---|---|
| DU_THAO | Dự thảo văn bản (Word hoặc PDF có chữ) | **Bắt buộc** | Gửi kèm công văn, đường dẫn QR, Cổng thông tin của cơ quan soạn thảo | Không góp ý được → dừng |
| CONG_VAN_DEN | Công văn xin ý kiến | Rất nên có | Văn thư, hệ thống quản lý văn bản | Không biết tên chính xác cơ quan nhận, số/ngày công văn, **phạm vi được hỏi**, hạn trả lời. Kính gửi, mở đầu để [CẦN BỔ SUNG]; có thể góp ý lan sang nội dung không được hỏi |
| TO_TRINH | Tờ trình / dự thảo tờ trình | Rất nên có | Hồ sơ dự thảo | Không đối chiếu được chính sách, bất cập, điểm mới; không kiểm tra được dự thảo đã thể hiện đúng chính sách chưa |
| CAN_CU_BO | Luật, nghị định chuyên ngành của Bộ liên quan đến dự thảo (bản hợp nhất mới nhất; luật vừa thông qua) | Rất nên có | CSDL quốc gia về pháp luật, Công báo, Cổng TTĐT Quốc hội | Ý về tính hợp pháp, thống nhất chỉ dựa vào hiểu biết chung của Claude (có mốc thời gian) → mức tin cậy thấp, phải kiểm tra lại. **Luật thông qua sau mốc hiểu biết của Claude thì không đối chiếu được gì** |
| HO_SO_QR | Tài liệu tải từ mã QR / đường dẫn trong công văn | Rất nên có | Quét QR bằng điện thoại, tải về thư mục hồ sơ | Claude không quét được QR, các tài liệu đó coi như không có |
| BANG_SO_SANH | Bảng so sánh / thuyết minh với văn bản hiện hành | Nên có | Hồ sơ dự thảo | Không biết điều nào mới, điều nào giữ nguyên; dễ góp ý vào nội dung cũ |
| VB_HIEN_HANH | Văn bản hiện hành bị thay thế/sửa đổi | Nên có (nếu thiếu bảng so sánh) | CSDL quốc gia về pháp luật | Không so sánh được quy định mới và cũ |
| BAO_CAO_DGTD | Báo cáo đánh giá tác động chính sách / tổng kết thi hành | Nên có | Hồ sơ dự thảo | Không góp ý được về chi phí, thủ tục hành chính, nguồn lực dựa trên số liệu |
| Y_KIEN_DON_VI | Ý kiến các Cục, đơn vị chuyên môn thuộc Bộ | Nên có | Văn bản/email các Cục gửi Vụ | Chỉ có góc nhìn pháp chế; vấn đề chính sách chỉ nêu được câu hỏi và phương án, không nêu được quan điểm của Bộ |
| CAN_CU_KHAC | Văn bản căn cứ thuộc lĩnh vực bộ khác | Tùy chọn | CSDL quốc gia về pháp luật | Chỉ ảnh hưởng ý về số hiệu, lần sửa đổi trong phần căn cứ |

## B. Thư viện chung (chuẩn bị một lần, dùng cho mọi vụ việc)

Đặt ở một thư mục riêng, ví dụ `D:\Claude Code\gop-y-du-thao\thu-vien-chung\`, truyền vào bằng `--them`.

| Dữ liệu | Mức | Nếu thiếu |
|---|---|---|
| Luật Ban hành văn bản quy phạm pháp luật (bản hiện hành) và nghị định hướng dẫn | Rất nên có | Ý về trình tự, thẩm quyền, hồ sơ dự thảo, kỹ thuật soạn thảo dựa vào hiểu biết chung, có thể chưa cập nhật |
| Nghị định quy định chức năng, nhiệm vụ của Bộ NN&MT | Rất nên có | Không khẳng định chắc được nhiệm vụ giao cho Bộ có đúng chức năng không |
| Nghị định 30/2020/NĐ-CP (thể thức văn bản) | Tùy chọn | Dùng thể thức mặc định đã có trong script |
| 3–5 công văn góp ý Vụ đã gửi (loại ngắn và loại chi tiết) | Nên có | Dùng văn phong mặc định của skill |
| Quy tắc riêng (file `quy-tac.docx` hoặc `.md`): mức chi tiết, người ký, nơi nhận, lỗi hay gặp | Tùy chọn | Dùng quy ước mặc định (chi tiết theo điều; TL. Bộ trưởng, KT. Vụ trưởng) |
| Danh sách Cục/đơn vị và lĩnh vực phụ trách (bản cập nhật) | Tùy chọn | Dùng danh sách tham khảo trong `linh-vuc-bo.md` |

## C. Cách trình bày cho người dùng

Đưa bảng gọn gồm 3 phần:
1. **Đã có**: loại – tên file.
2. **Còn thiếu**: chỉ liệt kê mục "Bắt buộc", "Rất nên có", "Nên có" (gộp "Tùy chọn" vào một dòng), mỗi dòng kèm cột "Nếu thiếu thì bản góp ý chưa làm được gì".
3. **Thông tin trích từ công văn**: cơ quan gửi, số/ngày, phạm vi được hỏi, **hạn trả lời** (nếu đã quá hạn thì nói rõ).

Kết thúc bằng một câu hỏi: bổ sung rồi chạy lại, hay làm tiếp với các giới hạn đã nêu.
