---
name: gop-y-du-thao-van-ban
description: Góp ý DỰ THẢO VĂN BẢN QUY PHẠM PHÁP LUẬT (luật, nghị định, quyết định, thông tư...) do bộ, ngành khác gửi xin ý kiến Bộ Nông nghiệp và Môi trường / Vụ Pháp chế. Trước khi góp ý, kiểm kê hồ sơ và báo rõ còn thiếu dữ liệu gì (công văn xin ý kiến, tờ trình, bảng so sánh, báo cáo đánh giá tác động, luật làm căn cứ, ý kiến các Cục, tài liệu qua mã QR) và nếu thiếu thì bản góp ý chưa làm được gì, để người dùng bổ sung hoặc đồng ý làm tiếp. Lọc các điều thuộc lĩnh vực của Bộ (đất đai, biển, môi trường, nước, rừng, thủy sản, nông nghiệp...), rà soát theo bộ tiêu chí (căn cứ, thẩm quyền, thống nhất pháp luật, nhiệm vụ giao Bộ/Sở, cơ sở dữ liệu, chuyển thẩm quyền, thủ tục, hiệu lực, kỹ thuật soạn thảo), xuất dự thảo công văn góp ý Word đúng thể thức NĐ 30 và ghi chú nội bộ ghi mức tin cậy từng ý. Dùng khi người dùng muốn "góp ý dự thảo", "cho ý kiến dự thảo nghị định/thông tư/luật", "trả lời công văn lấy ý kiến", "soạn công văn góp ý", "rà soát dự thảo của Bộ...", kể cả khi chỉ đưa đường dẫn thư mục chứa dự thảo và công văn xin ý kiến.
---

# Góp ý dự thảo văn bản (Vụ Pháp chế – Bộ NN&MT)

**Phân vai.** Script làm phần máy móc: đọc Word/PDF, phân loại hồ sơ, trích văn bản có mốc đoạn/trang, liệt kê điều,
căn cứ, điều có từ khóa thuộc lĩnh vực Bộ, đối chiếu dữ liệu còn thiếu; dựng Word và tự kiểm tra (tên cơ quan nhận,
số điều/khoản dẫn chiếu có thật, trích dẫn nguyên văn có trong hồ sơ, lặp từ, chính tả). **Claude** đọc hiểu, phát hiện vấn đề,
viết lời góp ý vào `gop-y.json`.

Vì sao làm vậy: chuyên viên chịu trách nhiệm từng ý trước lãnh đạo. Mỗi ý phải chỉ ra được điều khoản và căn cứ;
ý nào dựa vào hiểu biết chung (không có văn bản trong hồ sơ) phải nói rõ để chuyên viên kiểm tra. Hiểu biết pháp luật của Claude
có mốc thời gian – luật thông qua sau mốc đó Claude không biết, nên việc báo thiếu dữ liệu trước khi làm là phần cốt lõi của skill.

Đọc khi cần:
- `references/danh-muc-du-lieu.md` – dữ liệu cần có, mức độ, hậu quả khi thiếu (Bước 1).
- `references/tieu-chi-gop-y.md` – bộ tiêu chí rà soát (Bước 3).
- `references/linh-vuc-bo.md` – lĩnh vực, luật chuyên ngành, Cục phụ trách.
- `references/van-phong-cong-van.md` – bố cục, câu chữ, mức chi tiết (Bước 4).
- `references/schema-gop-y.md` – cấu trúc `gop-y.json`, quy tắc mức tin cậy (Bước 4).
- `HUONG-DAN.md` – hướng dẫn cho người dùng; đọc khi người dùng hỏi cách dùng skill.

## Lệnh

```bash
SK="<thư mục skill>"   # Base directory hiện khi skill được gọi
python "$SK/scripts/kiem_ke.py" <thu_muc_ho_so> [--them <thu_vien_chung> ...] [--ra <thu_muc_ket_qua>]
python "$SK/scripts/xuat_word.py" <thu_muc_ket_qua> [--cho-phep-loi]
```

Chạy với `PYTHONIOENCODING=utf-8`. Cần Python 3.10+ có `python-docx`, `pymupdf`
(thiếu thì `pip install -r "$SK/requirements.txt"`). Mặc định `--ra` = `<thu_muc_ho_so>/ket-qua`.
Nếu có thư mục `thu-vien-chung` (ví dụ `D:\Claude Code\gop-y-du-thao\thu-vien-chung`), luôn truyền bằng `--them`.

## Quy trình

### Bước 1 – Kiểm kê và báo dữ liệu (dừng lại hỏi người dùng)

1. Hỏi đường dẫn thư mục hồ sơ nếu người dùng chưa đưa. Chạy `kiem_ke.py`.
2. Đọc `kiem-ke-du-lieu.md` và `_trung-gian/kiem-ke.json`. Xem nhanh các file bị xếp "Chưa xác định" – mở .txt để tự phân loại lại nếu cần.
3. Bổ sung những gì script không tự thấy: luật chuyên ngành của Bộ liên quan nhưng **không nằm trong phần căn cứ** (ví dụ dự thảo quy định
   về khu vực biển mà căn cứ không có luật về biển), luật mới thông qua được nhắc trong công văn/tờ trình, văn bản dự thảo dẫn chiếu.
4. Trình bày cho người dùng theo mục C của `danh-muc-du-lieu.md`:
   **Đã có** / **Còn thiếu – nếu thiếu thì bản góp ý chưa làm được gì** / **Thông tin công văn** (phạm vi được hỏi, hạn trả lời; nói rõ nếu đã quá hạn).
   Nếu chưa có quy tắc riêng, hỏi thêm mức góp ý: chi tiết theo điều (mặc định) hay ngắn.
5. Hỏi một câu: *bổ sung rồi chạy lại, hay làm tiếp với các giới hạn trên?* và **dừng chờ trả lời**.
   - Không có dự thảo → dừng hẳn, chỉ báo cần dự thảo.
   - Nếu ngay từ đầu người dùng đã nói "cứ làm", "không cần bổ sung" thì không hỏi lại, nhưng vẫn đưa bảng thiếu dữ liệu vào câu trả lời cuối và ghi chú nội bộ.
   - Người dùng bổ sung file → chạy lại `kiem_ke.py`.

### Bước 2 – Đọc hồ sơ

- **Công văn xin ý kiến**: phạm vi được hỏi (thường là "nội dung liên quan lĩnh vực quản lý của Quý Cơ quan") – bám phạm vi này.
- **Tờ trình**: chính sách, bất cập, điểm mới, điều nào thể hiện chính sách nào.
- **Dự thảo**: đọc toàn văn phần căn cứ, quy định chung (giải thích từ ngữ, nguyên tắc, cơ quan), các điều ở mục
  "Điều có từ khóa thuộc lĩnh vực của Bộ", chương quản lý nhà nước/trách nhiệm, hiệu lực, chuyển tiếp. Danh sách từ khóa chỉ là gợi ý;
  đọc file .txt (dòng của mỗi điều có trong `kiem-ke.json` → `du_thao.dieu[].dong_txt`).
- **Văn bản luật, ý kiến các Cục, bảng so sánh, báo cáo** nếu có.
- **Văn bản góp ý Vụ đã gửi / quy tắc riêng** nếu có: bám văn phong, mức chi tiết, người ký theo đó.

### Bước 3 – Rà soát

Đi qua 10 nhóm trong `tieu-chi-gop-y.md`. Với mỗi vấn đề, ghi lại: điều khoản, câu trích nguyên văn ngắn (copy từ .txt),
căn cứ (file nào trong hồ sơ, hay hiểu biết chung), mức tin cậy. Vấn đề chính sách (chuyển thẩm quyền, giao nhiệm vụ mới, nguồn lực):
nêu vấn đề và phương án, đưa câu hỏi vào `ghi_chu_noi_bo.van_de_can_xin_y_kien` – không tự quyết quan điểm của Bộ khi chưa có ý kiến Cục.

### Bước 4 – Viết `gop-y.json`

Theo `schema-gop-y.md` và `van-phong-cong-van.md`. Lưu ý:
- `kinh_gui`: chép nguyên văn tên cơ quan từ tiêu đề công văn đến (kèm bộ chủ quản).
- Không bịa số hiệu, ngày, nội dung văn bản không có trong hồ sơ; chỗ chưa biết ghi `[CẦN BỔ SUNG: ...]`.
- Ý dựa vào hiểu biết chung về luật không có trong hồ sơ → `muc_tin_cay: "thấp"` + `viec_can_lam`.
- `ghi_chu_noi_bo.chua_lam_duoc`: những gì không làm được do thiếu dữ liệu (lấy từ Bước 1, viết cụ thể cho vụ việc này).

### Bước 5 – Xuất và tự kiểm tra

Chạy `xuat_word.py <thu_muc_ket_qua>`. Gặp **LỖI** (trích dẫn không có thật, điều/khoản không tồn tại, thiếu mức tin cậy) → sửa
`gop-y.json`, chạy lại. Chỉ dùng `--cho-phep-loi` khi đã tự xác minh lỗi là báo nhầm (ví dụ dẫn chiếu tới điều của văn bản khác) và ghi lý do vào `ghi_chu_noi_bo.khac`.
Đọc **CẢNH BÁO** (tên cơ quan, lặp từ, chính tả) và sửa những cái đúng.

### Bước 6 – Báo người dùng

- Đường dẫn 2 file: `Cong-van-gop-y-*.docx` (bản để sửa, trình ký) và `Ghi-chu-noi-bo-*.docx` (**không gửi kèm**).
- Tóm tắt các ý chính (mỗi ý một dòng, ý quan trọng nhất với Bộ lên trước).
- Giới hạn do thiếu dữ liệu và việc chuyên viên cần làm (vấn đề cần xin ý kiến, ý mức tin cậy thấp).
- Không gửi công văn, email cho ai; việc trình ký, phát hành do chuyên viên làm.

## Khi người dùng sửa và chạy lại
Sửa trực tiếp `gop-y.json` theo yêu cầu (thêm/bớt ý, đổi mức chi tiết, đổi người ký) rồi chạy lại `xuat_word.py`.
Nếu người dùng đã sửa file Word bằng tay, hỏi trước khi xuất đè (đổi `ten_file` để tạo bản mới).
