---
name: bao-cao-tham-dinh
description: Lập BÁO CÁO THẨM ĐỊNH dự thảo văn bản quy phạm pháp luật (thông tư, nghị định, quyết định, luật...) do đơn vị thuộc Bộ Nông nghiệp và Môi trường chủ trì soạn thảo, gửi Vụ Pháp chế thẩm định. Trước khi viết, kiểm kê hồ sơ thẩm định (dự thảo, phụ lục, Tờ trình, bản so sánh, bản đánh giá TTHC, báo cáo rà soát, báo cáo tổng kết, bản tổng hợp tiếp thu giải trình, công văn đề nghị thẩm định, giấy mời và kết quả họp thẩm định, văn bản căn cứ) và báo rõ còn thiếu gì, thiếu thì báo cáo chưa làm được gì; tự phát hiện file trùng, nhiều bản dự thảo khác nhau, ngày ban hành/chuỗi sửa đổi của cùng văn bản ghi khác nhau, số liệu ý kiến lệch nhau, tên dự thảo gọi khác nhau, dẫn chiếu nội bộ sai. Thẩm định theo 7 nhóm vấn đề chung và vấn đề cụ thể theo điều, xuất báo cáo Word đúng mẫu Vụ Pháp chế (BCTĐ-PC, thể thức NĐ 30, chú thích cuối trang), phiếu rà soát nội bộ ghi mức tin cậy từng ý và bảng theo dõi tiếp thu, giải trình. Dùng khi người dùng muốn "thẩm định dự thảo", "lập/viết báo cáo thẩm định", "rà soát hồ sơ thẩm định", "báo cáo thẩm định thông tư/nghị định", "ý kiến thẩm định của Vụ Pháp chế", kể cả khi chỉ đưa đường dẫn thư mục hồ sơ thẩm định.
---

# Báo cáo thẩm định dự thảo văn bản (Vụ Pháp chế – Bộ NN&MT)

**Phân vai.** Script làm phần máy móc: đọc Word/PDF/Excel, phân loại thành phần hồ sơ, trích văn bản có số dòng, tách điều/khoản/điểm,
đối chiếu chéo giữa các tài liệu, dựng Word và tự kiểm tra. **Claude** đọc hiểu, xác minh từng phát hiện của script, đánh giá theo 7 nhóm nội dung,
viết `tham-dinh.json`.

Vì sao: báo cáo thẩm định là văn bản của Vụ gửi đơn vị và báo cáo Lãnh đạo Bộ; một câu sai về hồ sơ ("chưa có Tờ trình" khi đã có) hay một căn cứ bịa
làm mất giá trị cả báo cáo. Hiểu biết pháp luật của Claude có mốc thời gian, nên mọi ý dựa vào văn bản không có trong hồ sơ phải ghi mức tin cậy thấp
để chuyên viên kiểm tra. Báo cáo trình ký phải sạch (đúng mẫu của Vụ); mức tin cậy, nguồn, việc cần kiểm tra để ở phiếu nội bộ.

Đọc khi cần:
- `references/ho-so-tham-dinh.md` – thành phần hồ sơ, mức, hậu quả khi thiếu; nghị định/luật khác thông tư ở đâu (Bước 1).
- `references/noi-dung-tham-dinh.md` – 7 nhóm vấn đề chung, vấn đề cụ thể, kết luận, mức độ, mức tin cậy (Bước 3).
- `references/van-phong-bao-cao.md` – bố cục, mở đầu, chú thích, câu chữ, nơi nhận, ký (Bước 4).
- `references/schema-tham-dinh.md` – cấu trúc `tham-dinh.json` và các kiểm tra của script (Bước 4–5).
- `references/loi-da-gap.md` – lỗi đã gặp ở bản thử; **đọc trước Bước 3**.
- `HUONG-DAN.md` – hướng dẫn cho người dùng; đọc khi người dùng hỏi cách dùng.

## Lệnh

```bash
SK="<thư mục skill>"   # Base directory hiện khi skill được gọi
python "$SK/scripts/kiem_ke.py" <thu_muc_ho_so> [--them <thu_vien_chung> ...] [--du-thao <file>] [--loai "Thông tư"] [--ra <thu_muc_ket_qua>]
python "$SK/scripts/xuat_word.py" <thu_muc_ket_qua> [--chi-kiem-tra] [--cho-phep-loi]
```

Chạy với `PYTHONIOENCODING=utf-8`. Cần Python 3.10+ có `python-docx`, `pymupdf`, `openpyxl` (thiếu: `pip install -r "$SK/requirements.txt"`).
Mặc định `--ra` = `<thu_muc_ho_so>/ket-qua`. Nếu thư mục hồ sơ là nơi lưu trữ chính thức của người dùng, đề nghị `--ra` ra ngoài
(ví dụ `D:\Claude Code\bao-cao-tham-dinh\<ten-vu-viec>\ket-qua`). Có thư viện chung (`D:\Claude Code\bao-cao-tham-dinh\thu-vien-chung`) thì luôn `--them`.

## Quy trình

### Bước 1 – Kiểm kê, báo hồ sơ (dừng lại hỏi người dùng)
1. Hỏi đường dẫn thư mục hồ sơ nếu chưa có. Chạy `kiem_ke.py`.
2. Đọc `kiem-ke-ho-so.md` và `_trung-gian/kiem-ke.json`. Mở các file "Chưa xác định", file PDF cần OCR, và **xác minh từng điểm ở mục D**
   (mở .txt đúng dòng; loại bỏ báo nhầm). Ngày ban hành ghi khác nhau: không tự quyết bên nào đúng nếu không có văn bản gốc.
3. Báo người dùng theo mục C của `ho-so-tham-dinh.md`: dự thảo dùng để thẩm định / đã có / còn thiếu + hậu quả / mâu thuẫn đã xác minh.
4. Hỏi gộp một lần (chỉ những gì chưa rõ): bản dự thảo nào nếu có nhiều bản; cuộc họp thẩm định đã họp chưa, có ghi chép ý kiến đại biểu không;
   văn bản đề nghị thẩm định (số, ngày) nếu thiếu; loại văn bản đầu ra nếu không phải thông tư do Vụ thẩm định; mức chi tiết (đầy đủ/rút gọn);
   **bổ sung rồi chạy lại, hay làm tiếp với các giới hạn trên** – rồi **dừng chờ trả lời**.
   - Không có dự thảo → dừng hẳn.
   - Người dùng đã nói "cứ làm" → không hỏi lại, nhưng vẫn đưa bảng thiếu dữ liệu vào câu trả lời cuối và phiếu nội bộ.
   - Người dùng bổ sung file → chạy lại `kiem_ke.py` (thêm `--du-thao` nếu đã chọn bản).

### Bước 2 – Đọc hồ sơ (theo thứ tự)
Văn bản đề nghị thẩm định (đơn vị hỏi riêng điều gì?) → Tờ trình (toàn văn) → dự thảo (toàn văn, mọi điều) → phụ lục (cấu trúc, số lượng, đối chiếu với điều
dẫn chiếu) → bản so sánh → bản đánh giá TTHC → báo cáo rà soát → báo cáo tổng kết → bản tổng hợp tiếp thu (ý kiến còn khác nhau, ý kiến "không tiếp thu")
→ biên bản/ghi chép họp → báo cáo thẩm định mẫu (BCTD_MAU: quan điểm Vụ đã nêu với dự thảo tương tự – giữ thống nhất quan điểm).
Dùng file .txt trong `_trung-gian/van-ban/` (mỗi dòng có `L<số>:`), `kiem-ke.json → du_thao.dieu[].dong_txt` để tìm điều.

### Bước 3 – Thẩm định
Đọc `loi-da-gap.md`, rồi đi qua 7 nhóm và phần cụ thể trong `noi-dung-tham-dinh.md`. Với mỗi vấn đề: vị trí, câu trích nguyên văn ngắn (copy từ .txt),
căn cứ, mức độ, đề xuất, mức tin cậy. Vấn đề chính sách lớn (hình thức văn bản, tách phụ lục kỹ thuật, chuyển thẩm quyền): nêu vấn đề và phương án,
ghi câu hỏi vào `noi_bo.can_xin_y_kien` – không tự quyết thay lãnh đạo.

**Tự phản biện trước khi viết**: (a) mỗi câu "hồ sơ chưa có/thiếu" có khớp kiểm kê? (b) mỗi văn bản viện dẫn có trong hồ sơ? không có → tin cậy thấp;
(c) có kết luận quá mức (thủ tục nội bộ ≠ TTHC; nhắc lại luật ≠ đặt nghĩa vụ mới)? (d) ý có lặp ở nhiều mục? (e) quan điểm có trái báo cáo thẩm định mẫu không – nếu khác, nêu lý do.

### Bước 4 – Viết `tham-dinh.json`
Theo `schema-tham-dinh.md` và `van-phong-bao-cao.md`. Lưu ý:
- `trich_yeu` chép tên từ tiêu đề dự thảo; `kinh_gui` = đơn vị chủ trì; chú thích 1 liệt kê đúng hồ sơ có trong kiểm kê.
- Không bịa số hiệu, ngày, tên người; chưa biết ghi `[CẦN BỔ SUNG: …]`.
- Ý có mã `TĐ-xx` dùng cho mọi kiến nghị (để vào phiếu nội bộ và bảng theo dõi); đoạn dẫn, nhận định chung không cần mã.
- Mã TĐ-xx, mức tin cậy, dấu (*) **không** in trong thân báo cáo – script tự đưa sang phiếu nội bộ.
- `noi_bo.gioi_han`: viết cụ thể những gì chưa đối chiếu được do thiếu dữ liệu.

### Bước 5 – Xuất và tự kiểm tra
Chạy `xuat_word.py <thu_muc_ket_qua>`. Gặp **LỖI** (trích dẫn không có thật, điều/khoản không tồn tại, nói thiếu tài liệu mà hồ sơ có, thiếu căn cứ/mức tin cậy)
→ sửa `tham-dinh.json`, chạy lại. Chỉ dùng `--cho-phep-loi` khi đã tự xác minh là báo nhầm và ghi lý do vào `noi_bo.khac`.
Đọc **CẢNH BÁO** (số hiệu không có trong hồ sơ, ngày lệch, kính gửi, trích yếu, thiếu đề mục, lặp từ) và sửa những cái đúng.

### Bước 6 – Báo người dùng
- Đường dẫn 3 file: `Bao-cao-tham-dinh-*.docx` (sửa tiếp, trình ký), `Phieu-ra-soat-noi-bo-*.docx` (**không gửi kèm**),
  `Bang-theo-doi-tiep-thu-*.docx` (gửi kèm nếu Vụ muốn đơn vị điền tiếp thu, giải trình).
- Kết luận đề xuất (đủ điều kiện / đủ sau khi tiếp thu / chưa đủ) và 5–8 ý quan trọng nhất, mỗi ý một dòng.
- Mâu thuẫn trong hồ sơ đã phát hiện; giới hạn do thiếu dữ liệu; các ý mức tin cậy thấp cần kiểm tra; câu hỏi cần xin ý kiến lãnh đạo.
- Không gửi văn bản, email cho ai; trình ký, phát hành do chuyên viên làm.

## Khi người dùng sửa và chạy lại
Sửa `tham-dinh.json` theo yêu cầu (thêm/bớt ý, rút gọn, đổi kết luận, đổi người ký) rồi chạy lại `xuat_word.py`.
Nếu người dùng đã sửa tay file Word, hỏi trước khi xuất đè (đổi `ten_file` để tạo bản mới).
Khi người dùng chỉ ra một lỗi mới của skill, thêm một dòng vào `references/loi-da-gap.md`.
