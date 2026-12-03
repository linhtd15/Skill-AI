---
name: ke-hoach-trien-khai
description: Lập KẾ HOẠCH TRIỂN KHAI của Bộ Nông nghiệp và Môi trường để thực hiện một văn bản cấp trên (quyết định phê duyệt đề án/chiến lược/chương trình của Thủ tướng, nghị quyết, chỉ thị của Chính phủ…) và công văn hướng dẫn của bộ chủ trì (thường kèm phụ lục danh mục nhiệm vụ của các bộ, biểu mẫu thống kê, kế hoạch của bộ chủ trì). Đọc hết văn bản nguồn (cả PDF scan), trích nhiệm vụ giao các bộ, đối chiếu chéo để tìm mốc thời hạn/phân công vênh nhau giữa các văn bản, hỏi chuyên viên những điểm cần quyết định, rồi xuất bộ dự thảo Word đúng thể thức NĐ 30 (Quyết định + Kế hoạch + Phụ lục nhiệm vụ, Tờ trình, Phiếu rà soát nội bộ, công văn cử đầu mối/báo cáo bộ chủ trì, công văn nội bộ giao các đơn vị) và biểu mẫu Excel cho các đơn vị điền. Dùng khi người dùng muốn "xây dựng kế hoạch triển khai", "kế hoạch thực hiện quyết định/đề án/nghị quyết", "triển khai công văn hướng dẫn của Bộ…", "giao nhiệm vụ cho các đơn vị thuộc Bộ", "cử đầu mối", "rà soát nhiệm vụ Bộ được giao", kể cả khi chỉ đưa đường dẫn thư mục chứa quyết định và công văn hướng dẫn.
---

# Kế hoạch triển khai của Bộ (Bộ NN&MT)

**Phân vai.** Script làm phần máy móc: đọc PDF/Word/Excel ra văn bản UTF-8 có số dòng, xuất ảnh trang cho PDF scan, dựng Word/Excel
đúng thể thức và tự kiểm tra (đếm nhiệm vụ, ngày hợp lệ, mốc đã qua/sắp đến, chỗ còn để trống). **Claude** đọc hiểu, trích nhiệm vụ,
đối chiếu, hỏi người dùng, viết đặc tả JSON.

Vì sao làm kỹ: Kế hoạch là văn bản Bộ trưởng ký và giao việc cho các Cục, Vụ. Một mốc thời hạn chép sai, một nhiệm vụ của bộ chủ trì
bị giao nhầm cho Bộ, hay một căn cứ dẫn sai điểm đều phải sửa sau khi đã ban hành. Văn bản nguồn hay **vênh nhau** (quyết định của Thủ tướng
ghi một mốc, công văn hướng dẫn ghi mốc khác) – việc chọn bên nào là quyết định của người dùng, không phải của Claude.

Đọc khi cần:
- `references/ra-soat-nguon.md` – đọc gì, trích gì, đối chiếu gì, bảng vênh, câu hỏi cho người dùng (Bước 1–3).
- `references/noi-dung-van-ban.md` – bố cục, văn phong từng văn bản đầu ra; phân công đơn vị trong Bộ; mốc nội bộ (Bước 4).
- `references/schema-dac-ta.md` – cấu trúc `van-ban.json`, `bieu-mau.json` (Bước 4–5).
- `references/loi-da-gap.md` – lỗi đã gặp; **đọc trước Bước 4**.
- `assets/vi-du-1949/` – ví dụ đầy đủ đã dùng thật (QĐ 1949/QĐ-TTg, CV 9257/BTP-CNTT): chép làm khung rồi sửa.
- `HUONG-DAN.md` – hướng dẫn cho người dùng; đọc khi người dùng hỏi cách dùng.

## Lệnh

```bash
SK="<thư mục skill>"   # Base directory hiện khi skill được gọi
export PYTHONIOENCODING=utf-8
python "$SK/scripts/doc_nguon.py" "<thư mục nguồn>" [--ra "<thư mục>/_trung-gian"]
python "$SK/scripts/xuat_van_ban.py" <van-ban.json> <thư mục ra> [--hom-nay dd/mm/yyyy] [--chi-kiem-tra]
python "$SK/scripts/xuat_bieu_mau.py" <bieu-mau.json> <thư mục ra>
python "$SK/scripts/kiem_tra_hien_thi.py" <thư mục ra> [--chi "01_*"]
```

Cần Python 3.10+ có `python-docx`, `pymupdf`, `openpyxl` (thiếu: `pip install -r "$SK/requirements.txt"`). Chạy script **không** kèm
`python -I` (cờ này ẩn thư viện cài ở thư mục người dùng). Mặc định kết quả ở `<thư mục nguồn>/Ket qua/`; đặc tả JSON lưu ở `Ket qua/_dac-ta/`.

## Quy trình

### Bước 0 – Chuẩn bị
- Đường dẫn người dùng dán có thể bị lặp (`D:\A\D:\A\B`): `doc_nguon.py` tự sửa, lấy đoạn ổ đĩa cuối.
- Ghi nhận **ngày hôm nay** (từ môi trường) – mọi mốc "trước ngày…", "kỳ báo cáo quý" phải so với ngày này.

### Bước 1 – Đọc toàn bộ nguồn
1. Chạy `doc_nguon.py`, đọc `kiem-ke.md`.
2. Đọc **toàn văn** từng `.txt` (không dừng ở trang đầu – phụ lục nhiệm vụ thường ở cuối).
3. PDF scan: mở **từng ảnh trang** trong `_trung-gian/anh/<tên>/` bằng Read. Không bỏ trang phụ lục khổ ngang.
4. Xác định vai trò từng văn bản: văn bản gốc (QĐ/NQ cấp trên) – hướng dẫn của bộ chủ trì (+ phụ lục nhiệm vụ, biểu mẫu) –
   kế hoạch của bộ chủ trì (chỉ để tham khảo bố cục, **không** phải nhiệm vụ của Bộ) – khác.

### Bước 2 – Trích nhiệm vụ và đối chiếu
Theo `references/ra-soat-nguon.md`: lập bảng nhiệm vụ giao "các bộ / bộ, cơ quan ngang bộ" (chủ trì và phối hợp), mốc thời hạn, chế độ
báo cáo, đầu mối, biểu mẫu; đối chiếu văn bản gốc ↔ hướng dẫn ↔ kế hoạch bộ chủ trì; ghi mọi chỗ vênh (mốc, chủ trì/phối hợp, giai đoạn,
tên nhiệm vụ) với vị trí cụ thể; tính các mốc gấp so với hôm nay.

### Bước 3 – Báo kết quả rà soát và hỏi (dừng chờ trả lời)
Trình bày ngắn: hồ sơ gồm gì (số hiệu, ngày, file), các mốc của Bộ theo thời gian, các điểm vênh (đánh số, dẫn vị trí). Sau đó hỏi gộp
một lần bằng AskUserQuestion (tối đa 4 câu, mỗi câu tự đứng được, có phương án khuyến nghị đặt đầu):
1. Hình thức: QĐ Bộ trưởng + Kế hoạch riêng / lồng ghép kế hoạch khác / chỉ nội dung Kế hoạch.
2. Đơn vị đầu mối của Bộ (gợi ý theo lĩnh vực – xem `noi-dung-van-ban.md`).
3. Phạm vi nhiệm vụ (chỉ nhiệm vụ giao các bộ / thêm dữ liệu, nhiệm vụ chuyên ngành của Bộ / kèm biểu mẫu / kèm công văn cử đầu mối).
4. Mỗi điểm vênh quan trọng: theo văn bản nào (khuyến nghị: văn bản có giá trị pháp lý cao hơn hoặc mốc sớm hơn).
Không hỏi điều đã suy ra được từ hồ sơ. Người dùng đã nói "cứ làm" → dùng phương án khuyến nghị, ghi rõ trong phiếu rà soát.

### Bước 4 – Viết đặc tả
Đọc `loi-da-gap.md`. Chép `assets/vi-du-1949/van-ban.json` (và `bieu-mau.json` nếu cần biểu mẫu) vào `Ket qua/_dac-ta/`, viết lại theo
hồ sơ mới và `noi-dung-van-ban.md`:
- Phụ lục: mỗi nhiệm vụ đủ 7 cột, cột "Căn cứ" dẫn **đúng điểm/mục giao việc cho các bộ** (không dẫn điểm giao cho bộ chủ trì).
- Lời văn ở Kế hoạch, Tờ trình phải khớp bảng (số nhiệm vụ, số nhóm, mốc) – script sẽ đếm lại.
- Không bịa số hiệu, ngày, họ tên, số điện thoại: để `[ … ]` (script tô vàng). Tên đơn vị của Bộ không chắc → vẫn ghi, đưa vào phiếu rà soát.
- Mốc nội bộ (đơn vị gửi Vụ đầu mối) lùi 5–7 ngày trước hạn của bộ chủ trì.
- Tiêu đề, trích yếu dài: tự ngắt thành các dòng ≤ khoảng 60 ký tự, ngắt ở chỗ hợp nghĩa.

### Bước 5 – Xuất và tự kiểm tra
1. `xuat_van_ban.py … --hom-nay <hôm nay>`; gặp **LỖI** thì sửa JSON, chạy lại. Đọc CẢNH BÁO, THÔNG TIN (mốc gấp, chỗ cần điền).
2. `xuat_bieu_mau.py` nếu có biểu mẫu.
3. `kiem_tra_hien_thi.py <thư mục ra>`; xem ảnh trang 1 mỗi file, trang đầu Phụ lục, trang chữ ký, mỗi sheet Excel. Tìm: chữ tràn/ngắt xấu
   ở tiêu đề, tên cơ quan xuống dòng lạ, ô bảng bị cắt chữ, trang trắng. Sửa rồi xuất lại. Có thể xóa `_kiem-tra/` sau khi xem.
4. Người dùng đã sửa tay file Word: hỏi trước khi xuất đè (đổi `ten_file` để tạo bản mới).

### Bước 6 – Báo người dùng
- Thư mục kết quả và bảng file (tên – nội dung – số trang).
- Phân công chính (đầu mối, đơn vị kỹ thuật, ai làm gì) trong vài dòng; các mốc gấp nhất.
- Điểm vênh đã xử lý thế nào; việc người dùng cần kiểm tra/điền (lấy từ THÔNG TIN "chỗ cần điền" và phiếu rà soát).
- Đề xuất bước tiếp theo (công văn cử đầu mối, công văn nội bộ + biểu mẫu) nếu chưa làm.
- Không gửi văn bản, email cho ai; trình ký, phát hành do chuyên viên làm.

## Khi người dùng sửa và chạy lại
Sửa JSON trong `_dac-ta/` theo yêu cầu rồi chạy lại script tương ứng. Khi người dùng chỉ ra một lỗi mới của skill, thêm một dòng vào
`references/loi-da-gap.md`.
