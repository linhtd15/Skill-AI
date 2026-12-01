---
name: tong-hop-bao-cao-tu-phap
description: Tổng hợp BÁO CÁO CÔNG TÁC TƯ PHÁP / PHÁP CHẾ cấp Bộ từ thư mục báo cáo của các Cục, Vụ, đơn vị (PDF ký số, Word, biểu Excel 04d/12d/18d theo Thông tư 17/2025/TT-BTP). Xuất 4 sản phẩm - dự thảo báo cáo Word đúng thể thức NĐ 30 (có chú thích cuối trang), phụ lục số liệu Excel (danh mục VBQPPL, số liệu theo đơn vị, biểu giám định/PBGDPL/pháp chế), bảng theo dõi đơn vị đã nộp/chưa nộp/nộp muộn/thiếu nội dung, và danh sách điểm cần chuyên viên kiểm tra lại có dẫn nguồn đến file, trang và đoạn văn gốc. Tự kiểm tra phép cộng, ngày ban hành văn bản lệch nhau, số hiệu thiếu năm, biểu cộng sai. Dùng khi người dùng muốn "tổng hợp báo cáo tư pháp", "báo cáo tổng kết công tác tư pháp/pháp chế năm", "tổng hợp báo cáo các đơn vị/các Cục", "nhiệm vụ, giải pháp công tác tư pháp năm tới", "theo dõi đơn vị nộp báo cáo", "rà soát số liệu báo cáo đơn vị", kể cả khi chỉ đưa đường dẫn thư mục báo cáo đơn vị gửi về Vụ Pháp chế.
---

# Tổng hợp báo cáo công tác tư pháp cấp Bộ

**Phân vai:** script làm phần máy móc (đọc PDF/Word/Excel, đọc biểu, cộng trừ, so ngày, so số hiệu, dựng Word/Excel). **Claude** đọc hiểu báo cáo từng đơn vị, ghi dữ liệu có trích dẫn nguyên văn vào `tong-hop.json`, rồi viết lời văn báo cáo `bao-cao.md`. Script **chặn xuất** nếu trích dẫn không có thật trong văn bản gốc.

Lý do chia như vậy: chuyên viên phải giải trình được từng con số trước lãnh đạo. Mọi con số trong sản phẩm cần truy được về file, trang và câu gốc. Phép tính do máy làm thì không sai do tính nhẩm.

Đọc trước khi làm:
- `references/nguyen-tac-chung.md` – không bịa, để `[CẦN BỔ SUNG: …]`.
- `references/quy-tac-tong-hop.md` – quy tắc nghiệp vụ, cấu trúc biểu 04d/12d/18d, lỗi thường gặp.
- `references/khung-bao-cao.md` – bố cục báo cáo Bộ, phần nào lấy từ đơn vị, phần nào là số liệu Vụ.
- `references/schema-tong-hop.md` – cấu trúc `tong-hop.json`, mã chỉ tiêu.
- `references/the-thuc-nd30.md` – thể thức (script đã áp dụng; đọc khi người dùng hỏi về thể thức).

## Lệnh

```bash
RUN="<thư mục skill>/scripts/run.py"           # thư mục skill = Base directory hiện khi skill được gọi
python "$RUN" cau-hinh   <thu_muc_du_an>                                   # tạo cau-hinh.xlsx mẫu
python "$RUN" trich-xuat <thu_muc_bao_cao_don_vi> [--du-an D] [--ra LAM_VIEC] [--tham-khao FILE|THU_MUC ...]
python "$RUN" kiem-tra   <lam_viec> [--doi-chieu FILE|THU_MUC ...]
python "$RUN" xuat       <lam_viec> [--cho-phep-loi]
python "$RUN" tu-kiem-tra                                                  # chỉ chạy khi người dùng yêu cầu hoặc sau khi sửa script
```

Chạy với `PYTHONIOENCODING=utf-8` để in tiếng Việt. Cần Python 3.10+ có `python-docx`, `openpyxl`, `pymupdf`. Thiếu thì chạy `pip install -r "<thư mục skill>/requirements.txt"`.

Mặc định: `--du-an` = thư mục cha của thư mục báo cáo đơn vị (nơi có `cau-hinh.xlsx`), `--ra` = `<du_an>/ket-qua-<năm>`.

## Cấu trúc thư mục dự án (khuyến nghị, không bắt buộc)

```
tong-hop-bao-cao-tu-phap/
├── cau-hinh.xlsx          năm, kỳ số liệu, hạn nộp, người ký, danh sách đơn vị phải nộp
├── 01-huong-dan/          công văn yêu cầu, đề cương (có thể trống)
├── 02-mau-dau-ra/         báo cáo Bộ năm trước + phụ lục (khuôn văn phong, danh mục để đối chiếu)
├── 03-mau-dau-vao/        MỖI ĐƠN VỊ MỘT THƯ MỤC CON (114_BC_CNTY_VP/, 4386_BC_TSKN/…)
├── 04-quy-tac.docx        quy tắc riêng của chuyên viên (nếu có)
└── ket-qua-2026/          SẢN PHẨM (script tạo)
```

## Quy trình

1. **Xác định đầu vào.** Hỏi tối thiểu: thư mục báo cáo đơn vị (bắt buộc). Năm báo cáo, hạn nộp, người ký lấy từ `cau-hinh.xlsx`. Chưa có thì chạy `cau-hinh`, báo người dùng file đã tạo và các ô nên điền (hạn nộp, danh sách đơn vị, người ký). **Vẫn làm tiếp** với giá trị mặc định, không chờ.

2. **Trích xuất.** Chạy `trich-xuat`, truyền `--tham-khao` cho `01-huong-dan`, `02-mau-dau-ra`, `04-quy-tac.docx` nếu có (file trống tự bỏ qua). Đọc bảng in ra:
   - Thư mục `[CHƯA KHAI BÁO]` → vẫn tổng hợp. Báo người dùng thêm đơn vị vào sheet DonVi.
   - Kiểm tra script chọn đúng văn bản chính (ưu tiên PDF ký số).
   - Nếu có `04-quy-tac.docx` có nội dung: đọc bản trích trong `_trung-gian/tham-khao/`. Quy tắc của người dùng **ưu tiên hơn** `quy-tac-tong-hop.md`.

3. **Kiểm tra tự động lần 1.** Chạy `kiem-tra <lam_viec> --doi-chieu <danh mục VBQPPL hoặc báo cáo năm trước>` nếu có (ở đây có thể dùng `02-mau-dau-ra`). Script tự phát hiện: ngày ban hành cùng một số hiệu nhưng khác nhau giữa các nguồn; năm trong số hiệu khác năm ban hành; số hiệu QPPL thiếu năm; biểu 04d/12d/18d cộng sai hoặc bỏ trống cột Tổng; file trống; bản nháp; trang scan. Đọc `_trung-gian/kiem-tra.json` để **không ghi trùng** những điểm này.

4. **Đọc từng đơn vị và ghi dữ liệu.** Với mỗi hồ sơ trong `kiem-ke.json`:
   - Đọc **toàn bộ** file `.txt` của văn bản chính trong `_trung-gian/van-ban/…`, có mốc `=== TRANG n ===` hoặc `[¶n]`. Đọc thêm số liệu biểu trong `kiem-ke.json` (khóa `bieu`). Biểu PDF: đọc `.txt` của biểu, ghi `nhap_tay_bieu`.
   - Ghi `_trung-gian/don-vi/<MA>.json` (mỗi đơn vị một file, cấu trúc như một phần tử `don_vi`, kèm `van_ban_qppl`, `phep_tinh`, `diem_kiem_tra` của đơn vị đó) theo `schema-tong-hop.md`. Đánh giá đủ 15 mục.
   - Chép trích dẫn **nguyên văn** từ file `.txt` (copy, không gõ lại). Ngắn, trong một trang.
   - Mọi tổng/tỉ lệ đơn vị ghi → `phep_tinh`. Lời văn ≠ biểu, nội dung mơ hồ, số liệu bất thường → `diem_kiem_tra`.
   - Từ 8 đơn vị trở lên: có thể giao mỗi tác tử con (subagent) vài đơn vị. Đưa cho tác tử đường dẫn skill, `kiem-ke.json` và yêu cầu ghi `don-vi/<MA>.json`. Kiểm lại một mẫu trích dẫn khi tác tử xong.

5. **Kiểm tra lần 2.** Chạy `kiem-tra <lam_viec>` (danh sách đối chiếu đã được lưu). Sửa mọi dòng **CHẶN** (trích dẫn không tìm thấy, sai cấu trúc) bằng cách chép lại đúng nguyên văn hoặc bỏ nguồn đó. **Không** sửa văn bản gốc cho khớp. Chạy lại đến khi hết CHẶN.

6. **Viết `_trung-gian/bao-cao.md`** theo `khung-bao-cao.md`:
   - Đủ 3 phần I, II, III và 14 mục của phần I. Mỗi mục: số liệu Vụ thì `[CẦN BỔ SUNG: … – số liệu Vụ Pháp chế]`. Nội dung từ đơn vị thì tổng hợp, nêu tên Cục khi liệt kê.
   - Số liệu đang có điểm kiểm tra mức cao: bọc `==…==` (tô vàng).
   - Chi tiết dài đưa xuống chú thích `[^n]`.
   - Có báo cáo năm trước trong tham khảo: dùng làm **khuôn văn phong và bố cục**, không chép số liệu năm trước.

7. **Xuất.** Chạy `xuat <lam_viec>`. Bị chặn thì quay lại bước 5. Kết quả trong `<lam_viec>/`:
   - `Du-thao-BC-tong-ket-cong-tac-tu-phap-<năm>.docx`
   - `Phu-luc-so-lieu-<năm>.xlsx` (PL1 danh mục VBQPPL, PL2 số liệu theo đơn vị, PL3 12d, PL4 04d, PL5 18d)
   - `Theo-doi-nop-bao-cao-<năm>.xlsx`
   - `Diem-can-kiem-tra-<năm>.xlsx`

8. **Báo cáo lại người dùng** (ngắn gọn, tiếng Việt):
   - Gửi 4 file (SendUserFile). Nói rõ đây là **dự thảo**, chưa trình ký.
   - Bảng nộp báo cáo: số đơn vị đã nộp, đúng hạn, muộn, chưa nộp.
   - 5–10 điểm kiểm tra mức **Cao** quan trọng nhất, mỗi điểm một dòng kèm nguồn.
   - Danh sách `[CẦN BỔ SUNG]` trong dự thảo, nhóm theo người cung cấp (Vụ Pháp chế, Văn phòng Bộ…).
   - Kiến nghị nội bộ đơn vị gửi Vụ (không đưa vào báo cáo gửi Bộ Tư pháp).

## Khi chạy lại

Đơn vị nộp bổ sung: chép vào thư mục báo cáo đơn vị, chạy lại `trich-xuat`, rồi chỉ đọc và ghi `don-vi/<MA>.json` cho đơn vị mới hoặc thay đổi. Các bước 5–7 chạy lại toàn bộ. Khi xuất lại, cột "Trạng thái" và "Ghi chú chuyên viên" trong `Diem-can-kiem-tra` được giữ nguyên (khớp theo Đơn vị + Vấn đề). File Word và phụ lục bị ghi đè: nếu người dùng đã sửa tay file Word, hỏi trước khi xuất lại. File đang mở trong Excel/Word thì báo người dùng đóng lại.

## Giới hạn cần nói với người dùng

- Không tự gửi, trình ký, hay sửa file gốc của đơn vị.
- Số liệu tổng của Bộ (do Vụ theo dõi) không suy ra được từ báo cáo đơn vị. Dự thảo để trống có đánh dấu.
- Trang scan không có lớp chữ: Claude đọc ảnh, script không kiểm được.
- Viện dẫn pháp lý trong dự thảo cần kiểm tra văn bản hiện hành.
