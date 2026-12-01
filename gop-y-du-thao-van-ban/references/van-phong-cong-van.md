# Văn phong và thể thức công văn góp ý

Script `xuat_word.py` đã lo thể thức trình bày (khổ A4, lề, phông Times New Roman, quốc hiệu, nơi nhận, chữ ký).
Tài liệu này hướng dẫn **lời văn** trong `gop-y.json`. Nếu hồ sơ/thư viện có văn bản Vụ đã gửi (loại GOP_Y_DA_GUI),
đọc và bám theo văn phong đó; nó ưu tiên hơn mẫu dưới đây.

## Bố cục

1. **Trích yếu**: `V/v góp ý dự thảo <tên văn bản>` – lấy tên dự thảo nguyên văn.
2. **Kính gửi**: tên cơ quan nhận **chép nguyên văn từ công văn xin ý kiến** (phần tiêu đề cơ quan gửi), kèm bộ chủ quản.
   Lỗi đã gặp: viết "Cục Giao dịch bảo đảm..." thay vì "Cục **Đăng ký** giao dịch bảo đảm..." (thiếu chữ trong tên Cục).
3. **Mở đầu**: `Ngày ... tháng ... năm ..., <cơ quan> có Công văn số ... đề nghị góp ý dự thảo ... Sau khi nghiên cứu, Bộ Nông nghiệp và Môi trường (Vụ Pháp chế) có ý kiến như sau:`
4. **Thân**: chia mục `1. Về ...`, trong mục dùng `a)`, `b)`, `c)`; ý phụ dùng `-`. Mỗi ý: **nêu điều khoản → nêu vấn đề → đề nghị**.
   Mục đầu thường là góp ý chung (căn cứ, sự phù hợp với luật mới), sau đó góp ý cụ thể theo thứ tự điều của dự thảo, cuối cùng là kỹ thuật soạn thảo.
5. **Kết**: `Trên đây là ý kiến của Bộ Nông nghiệp và Môi trường, trân trọng gửi Quý Cục nghiên cứu, tổng hợp./.`
6. **Nơi nhận**: `- Như trên;` `- Bộ trưởng (để báo cáo);` `- Vụ trưởng (để báo cáo);` `- Lưu: VT, PC.` (thêm Cục liên quan "để biết" nếu đã lấy ý kiến Cục).
7. **Ký**: mặc định `TL. BỘ TRƯỞNG / KT. VỤ TRƯỞNG VỤ PHÁP CHẾ / PHÓ VỤ TRƯỞNG`, để trống họ tên.
   Nếu công văn xin ý kiến gửi Bộ (không phải gửi Vụ) hoặc dự thảo là luật, nghị định quan trọng, quyền ký có thể là Lãnh đạo Bộ – hỏi người dùng nếu quy tắc riêng không nói.

## Câu chữ quen dùng

- Thống nhất: "Bộ Nông nghiệp và Môi trường cơ bản thống nhất với dự thảo ..."
- Đề nghị sửa: "Đề nghị Quý Cục nghiên cứu, chỉnh lý ...", "Đề nghị rà soát, bảo đảm thống nhất với ..."
- Đề nghị bổ sung: "Đề nghị bổ sung ... vào phần căn cứ ban hành."
- Đề nghị làm rõ: "Đề nghị làm rõ ...", "Đề nghị thuyết minh lý do ..."
- Vấn đề chính sách: "Đề nghị Quý Cục cân nhắc ...", "Đề nghị nghiên cứu phương án ..."
- Kiểm tra số liệu: "Đề nghị kiểm tra, chỉnh lý cho chính xác."
- Xưng hô: cơ quan nhận là "Quý Cục" / "Quý Bộ" / "cơ quan chủ trì soạn thảo"; không dùng "các bạn", "chúng tôi".

Tránh: khẳng định nội dung luật khi không có văn bản trong hồ sơ; giọng phê phán; ý quá dài (một ý ≤ 5–6 câu).

## Mức chi tiết

- **Chi tiết (mặc định)**: góp ý theo từng điều khoản, như bản thử Nghị định đăng ký biện pháp bảo đảm (6 nhóm ý).
- **Ngắn**: 1–2 đoạn góp ý chung, dùng khi Vụ chỉ tổng hợp hoặc các Cục đã góp ý riêng.
  Ví dụ thực tế (Công văn 13487/BNNMT-PC ngày 25/11/2026): chỉ một đoạn đề nghị rà soát, cập nhật theo Luật Đất đai (sửa đổi)
  và Luật Tài nguyên, môi trường biển và hải đảo (sửa đổi) vừa thông qua, và đề nghị tiếp thu ý kiến các đơn vị thuộc Bộ.
- Khi không rõ, làm bản chi tiết; trong câu trả lời gợi ý người dùng có thể rút gọn.

## Tự soát trước khi xuất
- Tên cơ quan nhận khớp công văn đến (script cảnh báo nếu không khớp).
- Không lặp từ ("thì thì"), không thiếu chữ ("bảo đồng bộ" → "bảo đảm đồng bộ").
- Số điều, khoản dẫn có thật (script kiểm tra).
