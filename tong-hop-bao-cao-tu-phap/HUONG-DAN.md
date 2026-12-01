# Hướng dẫn sử dụng skill tổng hợp báo cáo công tác tư pháp

Skill `tong-hop-bao-cao-tu-phap` đọc báo cáo các Cục, Vụ, đơn vị gửi về Vụ Pháp chế (PDF ký số, Word, biểu Excel), rồi lập 4 sản phẩm:

| Sản phẩm | Tên file | Dùng để |
|---|---|---|
| Dự thảo báo cáo Bộ | `Du-thao-BC-tong-ket-cong-tac-tu-phap-<năm>.docx` | Sửa tiếp trong Word, trình lãnh đạo Vụ. Đúng thể thức NĐ 30, có chú thích cuối trang, chỗ cần bổ sung/kiểm tra **tô vàng** |
| Phụ lục số liệu | `Phu-luc-so-lieu-<năm>.xlsx` | PL1 danh mục VBQPPL; PL2 số liệu theo đơn vị; PL3 giám định (12d); PL4 PBGDPL (04d); PL5 pháp chế (18d) |
| Theo dõi nộp báo cáo | `Theo-doi-nop-bao-cao-<năm>.xlsx` | Ai đã nộp, chưa nộp, nộp muộn bao nhiêu ngày, thiếu biểu nào, thiếu mục nào |
| Điểm cần kiểm tra | `Diem-can-kiem-tra-<năm>.xlsx` | Danh sách số liệu sai, lệch, thiếu; mỗi dòng có tên file gốc (bấm để mở), trang/đoạn và câu trích nguyên văn |

Tất cả nằm trong thư mục `ket-qua-<năm>` của thư mục dự án.

---

## 1. Chuẩn bị (lần đầu)

### 1.1. Máy tính

Cần Python 3.10 trở lên (máy này đã có). Nếu chuyển sang máy khác, mở PowerShell và chạy:

```powershell
pip install -r "D:\Claude Code\.claude\skills\tong-hop-bao-cao-tu-phap\requirements.txt"
```

Máy có Microsoft Word thì đọc được cả file `.doc` (Word cũ); không có Word thì lưu lại thành `.docx`.

### 1.2. Thư mục dự án

```
D:\Claude Code\tong-hop-bao-cao-tu-phap\
├── cau-hinh.xlsx       ← khai báo năm, hạn nộp, người ký, danh sách đơn vị
├── 01-huong-dan\       ← công văn yêu cầu của Vụ, của Bộ Tư pháp, đề cương (nếu có)
├── 02-mau-dau-ra\      ← báo cáo Bộ năm trước + phụ lục (làm khuôn văn phong, để đối chiếu)
├── 03-mau-dau-vao\     ← BÁO CÁO CÁC ĐƠN VỊ: mỗi đơn vị một thư mục con
│   ├── 114_BC_CNTY_VP\
│   ├── 4386_BC_TSKN\
│   └── 4680_MT_CSPC\
└── 04-quy-tac.docx     ← quy tắc riêng của anh/chị (nếu có)
```

**Quy ước quan trọng nhất:** mỗi đơn vị một thư mục con trong `03-mau-dau-vao`, đặt tên có chứa **mã đơn vị** (ví dụ `4680_MT_CSPC` chứa `MT`). Cứ chép nguyên các file đơn vị gửi vào, kể cả bản nháp; skill tự chọn bản ký số.

Thư mục 01, 02 và file 04 **không bắt buộc**. Thiếu công văn yêu cầu thì skill vẫn chạy được.

### 1.3. File cấu hình `cau-hinh.xlsx`

File đã được tạo sẵn. Mở bằng Excel và điền:

**Sheet `Chung`** – sửa ở cột B:

| Ô | Điền gì | Nếu để trống |
|---|---|---|
| `han_nop_don_vi` | Hạn đơn vị gửi báo cáo về Vụ, ví dụ `20/11/2026` | Bảng theo dõi ghi "Đã nộp (chưa xác định hạn)", không tính muộn |
| `nguoi_ky` | Họ tên người ký | Dự thảo ghi `[CẦN BỔ SUNG: họ tên người ký]` |
| `quyen_han_ky`, `chuc_vu_ky` | `KT. BỘ TRƯỞNG` / `THỨ TRƯỞNG` | Giữ mặc định |
| `thang_ban_hanh` | Tháng ban hành dự kiến, ví dụ `11` | Lấy tháng hiện tại |
| `noi_nhan` | Các dòng nơi nhận, ngăn cách bằng `\|` | Giữ mặc định |
| `ky_so_lieu_tu`, `ky_so_lieu_den` | Kỳ số liệu | 01/01 – 31/10 |
| `cv_bo_tu_phap` | Công văn Bộ Tư pháp yêu cầu báo cáo | Dùng câu mặc định năm 2026 |

**Sheet `DonVi`** – mỗi dòng một đơn vị **phải** báo cáo:

- **Mã**: viết tắt, không dấu (`CNTY`, `TSKN`, `MT`…).
- **Từ khóa nhận diện**: chữ có trong tên thư mục của đơn vị; nhiều từ khóa thì ngăn cách bằng `;`.
- **Biểu phải nộp**: `04d, 12d, 18d`. Bỏ biểu đơn vị không phải nộp (ví dụ đơn vị không làm giám định thì bỏ `12d`).
- **Ngày nhận báo cáo** (tùy chọn): ngày Vụ thực nhận, nếu khác ngày ký.

Hiện đã có sẵn 13 Cục lấy từ báo cáo mẫu. **Cần bổ sung** các Cục, Vụ, đơn vị sự nghiệp còn lại, rồi xóa dòng `[CẦN BỔ SUNG…]`. Đơn vị không có trong danh sách vẫn được tổng hợp nếu có nộp, nhưng không bị đánh dấu "chưa nộp" khi vắng.

---

## 2. Dùng hằng ngày

### 2.1. Gọi skill

Mở Claude Code tại thư mục `D:\Claude Code`, rồi gõ một trong hai cách:

- `/tong-hop-bao-cao-tu-phap` kèm yêu cầu, hoặc
- nói tự nhiên, Claude tự nhận ra và gọi skill.

Ví dụ câu lệnh:

> Tổng hợp báo cáo công tác tư pháp năm 2026 từ thư mục `tong-hop-bao-cao-tu-phap\03-mau-dau-vao`.

> Có thêm báo cáo của Cục Quản lý đất đai, tôi đã chép vào `03-mau-dau-vao\5120_QLDD_PC`. Cập nhật lại bộ tổng hợp.

> Chỉ cho tôi bảng theo dõi: đơn vị nào chưa nộp, đơn vị nào thiếu biểu?

> Rà soát số liệu báo cáo của Cục Môi trường, đối chiếu với danh mục văn bản trong `02-mau-dau-ra`.

### 2.2. Claude sẽ làm gì

1. **Kiểm kê**: liệt kê từng thư mục → đơn vị nào, văn bản chính là file nào, bản nháp nào bị bỏ qua, biểu nào đọc được.
2. **Kiểm tra tự động**: so ngày ban hành của cùng một văn bản giữa các báo cáo, phát hiện số hiệu thiếu năm, biểu cộng sai, file trống, bản scan.
3. **Đọc từng báo cáo** và ghi số liệu, mỗi số liệu đều kèm câu trích **nguyên văn** từ văn bản gốc.
4. **Kiểm tra lần 2**: máy tự tính lại mọi phép cộng, tỉ lệ; **chặn xuất** nếu có câu trích không tìm thấy trong file gốc.
5. **Viết dự thảo** theo bố cục báo cáo Bộ năm trước.
6. **Xuất 4 file** và tóm tắt kết quả: tình hình nộp, các điểm mức Cao, danh sách chỗ `[CẦN BỔ SUNG]`.

Thời gian: khoảng 1–2 phút mỗi đơn vị cho phần đọc. Với 18 đơn vị, Claude có thể chia cho nhiều tác tử đọc song song.

---

## 3. Đọc kết quả

### 3.1. Dự thảo Word

- **Tô vàng** `[CẦN BỔ SUNG: … – Vụ Pháp chế]`: số liệu tổng của Bộ mà chỉ Vụ có (tổng thông tư ban hành, kiểm soát thủ tục hành chính, kiểm tra theo thẩm quyền, tổng phản ánh kiến nghị…). Báo cáo đơn vị không có các số này, nên skill **không tự điền**.
- **Tô vàng** con số: số liệu đang có điểm kiểm tra mức Cao, xem chú thích cuối trang và file điểm kiểm tra.
- Phần trích dẫn pháp lý có ghi "(kiểm tra văn bản hiện hành)": cần đối chiếu văn bản đang có hiệu lực.

### 3.2. File điểm cần kiểm tra

| Cột | Ý nghĩa |
|---|---|
| Mức độ | **Cao** = sai/lệch số liệu sẽ đưa vào báo cáo Bộ; **Trung bình** = thiếu, mơ hồ, cần xác minh; **Thấp** = chính tả, định dạng, hồ sơ |
| Loại | Sai số học · Không khớp giữa các nguồn · Thiếu · Sai số hiệu · Cần xác minh · Hồ sơ |
| Giá trị ghi / đối chiếu | Ví dụ ghi `89`, tính lại `141` |
| File nguồn | **Bấm để mở** file gốc |
| Vị trí | `trang 3` (PDF), `đoạn 12` (Word), `sheet …, dòng 8` (Excel) |
| Trích nguyên văn | Câu gốc để tìm nhanh (Ctrl+F trong file PDF) |
| Phát hiện bởi | `Tự động` (máy tính toán/so sánh) · `Claude` (đọc hiểu) · `Claude + script` (Claude chỉ ra, máy tính lại) |
| Trạng thái | Chọn: Chưa xử lý / Đã xác minh - đúng / Đã sửa / Đề nghị đơn vị sửa / Bỏ qua |
| Ghi chú chuyên viên | Ghi tự do |

Cột Trạng thái và Ghi chú **được giữ lại** khi chạy lại skill (khớp theo Đơn vị + Vấn đề). Nhớ **đóng file Excel** trước khi bảo Claude xuất lại.

### 3.3. Bảng theo dõi nộp báo cáo

- Sheet **Theo dõi**: màu đỏ = chưa nộp; vàng = nộp muộn; xanh = đúng hạn; xám = chưa xác định hạn.
- Sheet **Nội dung theo mục**: ma trận đơn vị × 15 mục (Có / KPS = không phát sinh / Thiếu / Riêng = báo cáo ở văn bản khác). Rê chuột vào ô "Có" để xem tóm tắt.
- Sheet **Tổng hợp**: đếm số đơn vị theo trạng thái.

### 3.4. Phụ lục số liệu

- Rê chuột vào ô số để xem **nguồn và câu trích**.
- Ô trống = đơn vị không báo cáo chỉ tiêu đó (không có nghĩa là 0).
- Cột Tổng cộng là phép cộng cơ học. Với văn bản nhiều đơn vị cùng tham gia, cần loại trùng trước khi đưa vào báo cáo Bộ.

---

## 4. Các tình huống thường gặp

| Tình huống | Làm gì |
|---|---|
| Đơn vị nộp bổ sung, nộp lại | Chép vào thư mục của đơn vị đó (hoặc thư mục mới), bảo Claude "cập nhật lại". Chỉ đơn vị thay đổi được đọc lại |
| Thư mục bị báo "CHƯA KHAI BÁO" | Thêm đơn vị hoặc từ khóa vào sheet DonVi |
| Báo cáo là bản scan (ảnh) | Skill cảnh báo; Claude đọc ảnh nhưng số liệu không được máy kiểm tra. Nên xin đơn vị bản điện tử |
| Biểu gửi dạng PDF | Claude đọc và nhập tay, có ghi nguồn; đối chiếu lại ở sheet PL tương ứng |
| Có danh mục VBQPPL của Vụ | Đặt vào `02-mau-dau-ra` hoặc nói "đối chiếu với file …". Skill so ngày ban hành từng văn bản |
| Có quy tắc riêng | Ghi vào `04-quy-tac.docx` (ví dụ "không đưa nghị quyết cá biệt vào phụ lục", "giám định lấy theo số liệu Vụ"). Claude ưu tiên quy tắc này |
| Có công văn yêu cầu mới (2369/PC, 8610/BTP-VP) | Đặt vào `01-huong-dan` (dạng PDF/Word). Claude dùng đề cương mới thay khung mặc định |
| Đã sửa tay file Word dự thảo | Đổi tên file trước khi chạy lại, vì file Word bị ghi đè |
| Tên Bộ muốn xuống 2 dòng | Ô `co_quan_ban_hanh` ghi `BỘ NÔNG NGHIỆP\|VÀ MÔI TRƯỜNG` |

---

## 5. Những gì skill KHÔNG làm

- Không tự gửi, trình ký, hay sửa file gốc của đơn vị.
- Không tự điền số liệu tổng của Bộ (Vụ theo dõi). Không chép số liệu năm trước sang năm nay.
- Không tự quyết số nào đúng khi hai nguồn lệch nhau; chỉ đưa vào danh sách kiểm tra.
- Không thay thế việc đối chiếu văn bản pháp luật hiện hành.

---

## 6. Dành cho người bảo trì skill

```
.claude\skills\tong-hop-bao-cao-tu-phap\
├── SKILL.md                    quy trình cho Claude
├── HUONG-DAN.md                tài liệu này
├── requirements.txt
├── references\
│   ├── khung-bao-cao.md        bố cục báo cáo Bộ, nguồn từng mục, văn phong
│   ├── quy-tac-tong-hop.md     quy tắc nghiệp vụ, cấu trúc biểu 04d/12d/18d, lỗi thường gặp
│   ├── schema-tong-hop.md      cấu trúc dữ liệu Claude ghi
│   ├── nguyen-tac-chung.md     nguyên tắc chung của bộ skill
│   └── the-thuc-nd30.md        thể thức NĐ 30
└── scripts\
    ├── run.py                  lệnh: cau-hinh, trich-xuat, kiem-tra, xuat, tu-kiem-tra
    ├── cau_hinh.py             tạo/đọc cau-hinh.xlsx
    ├── trich_xuat.py           đọc PDF/Word/Excel, chọn bản chính, đọc biểu
    ├── kiem_tra.py             kiểm tra tự động, xác minh trích dẫn, tính lại phép cộng
    ├── xuat_word.py            dự thảo Word (NĐ 30, chú thích cuối trang)
    ├── xuat_excel.py           3 file Excel
    └── tu_kiem_tra.py          16 bài kiểm tra trên dữ liệu giả lập
```

Sau khi sửa script, chạy kiểm tra:

```powershell
python "D:\Claude Code\.claude\skills\tong-hop-bao-cao-tu-phap\scripts\run.py" tu-kiem-tra
```

Khi Bộ Tư pháp đổi biểu mẫu thống kê (thay Thông tư 17/2025/TT-BTP), cập nhật mục 2 của `references/quy-tac-tong-hop.md` và hàm `kiem_tra_mot_bieu` trong `scripts/kiem_tra.py`.
