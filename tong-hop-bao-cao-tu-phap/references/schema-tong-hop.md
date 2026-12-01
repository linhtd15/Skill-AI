# Cấu trúc `tong-hop.json`

File do Claude viết sau khi đọc báo cáo các đơn vị, đặt tại `<lam_viec>/_trung-gian/tong-hop.json`.
Script dùng file này để kiểm tra trích dẫn, tính lại phép cộng, lập phụ lục Excel và bảng theo dõi.

## Quy ước chung

- **`nguon`** luôn là danh sách các đối tượng `{"file", "vi_tri", "trich"}`:
  - `file`: đường dẫn tương đối như trong `kiem-ke.json` (ví dụ `114_BC_CNTY_VP/BC_...signed.pdf`). Với tài liệu tham khảo thì dùng `tham-khao/<tên file>`.
  - `vi_tri`: `trang 3` (PDF), `đoạn 12` (Word), `sheet 12d_GĐTP, dòng 9` (Excel). Lấy từ mốc trong file `.txt` đã trích.
  - `trich`: **chép nguyên văn** một đoạn liên tục, ngắn (10–40 từ) và nằm gọn trong một trang. Không sửa chính tả, không ghép câu, không thêm "...". Script so khớp sau khi gộp khoảng trắng; không khớp thì **chặn xuất**.
- Số liệu ghi bằng số (`8589800000`, `93.7`), không ghi chuỗi có dấu chấm phân cách.
- Ngày ghi `dd/mm/yyyy`.

## Khung

```json
{
  "don_vi": [ ... ],
  "van_ban_qppl": [ ... ],
  "phep_tinh": [ ... ],
  "diem_kiem_tra": [ ... ]
}
```

### `don_vi[]` – mỗi đơn vị đã nộp một phần tử

```json
{
  "ma": "CNTY",
  "ten": "Cục Chăn nuôi và Thú y",
  "thu_muc": "114_BC_CNTY_VP",
  "van_ban": {"so": "114/BC-CNTY-VP", "ngay": "12/11/2026", "file": "114_BC_CNTY_VP/BC_...signed.pdf"},
  "muc": {
    "chi_dao":   {"trang_thai": "co", "tom_tat": "Chỉ đạo các phòng ưu tiên nguồn lực xây dựng VBQPPL...",
                  "nguon": [{"file": "...", "vi_tri": "trang 1", "trich": "Lãnh đạo Cục Chăn nuôi và Thú y thường xuyên chỉ đạo sát sao"}]},
    "ho_tro_dn": {"trang_thai": "khong_phat_sinh", "tom_tat": "Không thực hiện hỗ trợ pháp lý; có trả lời kiến nghị địa phương về Beta-agonist."},
    "htqt":      {"trang_thai": "bao_cao_rieng", "tom_tat": "Báo cáo theo Công văn số 2580/PC"},
    "danh_gia":  {"trang_thai": "thieu"}
  },
  "so_lieu": [
    {"chi_tieu": "vb_tt", "gia_tri": 8, "ghi_chu": "Chủ trì",
     "nguon": [{"file": "...", "vi_tri": "trang 1", "trich": "Cục chủ trì xây dựng, trình Bộ trưởng ban hành 08 Thông tư"}]}
  ],
  "nhap_tay_bieu": [
    {"ma": "18d", "gia_tri": {"4": 6, "5": 6, "8": 5, "9": 1, "10": 2, "11": 4},
     "nguon": [{"file": "4386_BC_TSKN/TSKN_ Bieu 18d...pdf", "vi_tri": "trang 1", "trich": "..."}]}
  ],
  "ghi_chu": "Nộp kèm 2 bản nháp Word; dùng bản ký số."
}
```

- `muc`: khóa là một trong 15 mục (bảng dưới). `trang_thai`:
  - `co` – có nội dung; viết `tom_tat` 1–3 câu, giữ số liệu chính, kèm `nguon`.
  - `khong_phat_sinh` – đơn vị ghi rõ không phát sinh / không có hoạt động.
  - `bao_cao_rieng` – đơn vị nói sẽ báo cáo ở văn bản khác.
  - `thieu` – báo cáo không đề cập mục này.
- `so_lieu`: chỉ tiêu theo danh mục mã dưới đây. Chỉ tiêu ngoài danh mục: thêm `"nhan"` và `"don_vi_tinh"`. **Chỉ ghi số đơn vị thực sự báo cáo**; không suy ra, không cộng thay đơn vị.
- `nhap_tay_bieu`: chỉ dùng cho biểu dạng PDF/ảnh (script không đọc được). Khóa là số cột của biểu (xem nhãn cột ở `references/quy-tac-tong-hop.md`).

| Khóa mục | Nội dung |
|---|---|
| `chi_dao` | 1. Chỉ đạo, điều hành |
| `xay_dung` | 2. Xây dựng VBQPPL |
| `ra_soat` | 3. Rà soát VBQPPL |
| `kiem_tra` | 4. Kiểm tra, xử lý VBQPPL |
| `hop_nhat_phap_dien` | 5. Hợp nhất, pháp điển |
| `thi_hanh_xlvphc` | 6. Thi hành pháp luật, theo dõi THPL; quản lý XLVPHC |
| `pbgdpl` | 7. Phổ biến, giáo dục pháp luật |
| `giam_dinh` | 8. Giám định tư pháp |
| `ho_tro_dn` | 9. Hỗ trợ pháp lý cho doanh nghiệp |
| `boi_thuong` | 10. Bồi thường nhà nước |
| `htqt` | 11. Hợp tác quốc tế về pháp luật |
| `danh_gia` | 12. Đánh giá chung (kết quả, tồn tại, hạn chế) |
| `to_chuc_phap_che` | 13. Tổ chức, người làm công tác pháp chế (Biểu 18d) |
| `ke_hoach` | II. Kế hoạch, nhiệm vụ năm sau |
| `kien_nghi` | III. Đề xuất, kiến nghị |

**Mã chỉ tiêu** (`so_lieu[].chi_tieu`):

| Mã | Chỉ tiêu | ĐVT |
|---|---|---|
| `vb_luat` | Dự án luật chủ trì đã được thông qua | dự án |
| `vb_nd` | Nghị định chủ trì đã ban hành | văn bản |
| `vb_nq_cp` | Nghị quyết Chính phủ (QPPL) đã ban hành | văn bản |
| `vb_qd_ttg` | Quyết định TTg (QPPL) đã ban hành | văn bản |
| `vb_tt` | Thông tư chủ trì đã ban hành | văn bản |
| `vb_dang_xd` | Dự thảo VBQPPL đang xây dựng, trình | văn bản |
| `rs_so_vb` | VBQPPL đã rà soát | văn bản |
| `rs_kien_nghi_xl` | VBQPPL kiến nghị xử lý sau rà soát | văn bản |
| `kt_tu_kiem_tra` | VBQPPL đã tự kiểm tra | văn bản |
| `kt_trai_pl` | VBQPPL có dấu hiệu trái pháp luật | văn bản |
| `hn_vbhn` | Văn bản hợp nhất đã ký ban hành | văn bản |
| `xl_bien_ban` | Biên bản VPHC đã lập | biên bản |
| `xl_qd_xu_phat` | Quyết định xử phạt VPHC | quyết định |
| `xl_tien_phat` | Tổng tiền phạt | đồng |
| `pb_hoi_nghi` | Hội nghị, lớp tập huấn PBGDPL | cuộc |
| `pb_luot_nguoi` | Lượt người tham dự PBGDPL | lượt người |
| `pb_kinh_phi` | Kinh phí PBGDPL | đồng |
| `gd_tiep_nhan` | Vụ việc giám định tư pháp tiếp nhận | vụ việc |
| `gd_ket_luan` | Vụ việc đã có kết luận giám định | vụ việc |
| `dn_pakn_tiep_nhan` | Phản ánh, kiến nghị VBQPPL tiếp nhận | phản ánh |
| `dn_pakn_da_xl` | Phản ánh, kiến nghị đã xử lý | phản ánh |
| `bt_vu_viec` | Vụ việc bồi thường nhà nước | vụ việc |
| `qt_hoat_dong` | Hoạt động hợp tác quốc tế về pháp luật | hoạt động |
| `pc_tong` | Người làm công tác pháp chế | người |
| `pc_chuyen_trach` | Trong đó: chuyên trách | người |

### `van_ban_qppl[]` – danh mục văn bản cho Phụ lục 1

```json
{"nhom": "bo_truong", "loai": "Thông tư", "so": "49/2026/TT-BNNMT", "ngay": "30/10/2026",
 "trich_yeu": "Quy định về kiểm soát giết mổ và kiểm tra vệ sinh thú y",
 "don_vi": "CNTY", "tinh_trang": "da_ban_hanh",
 "nguon": [{"file": "...", "vi_tri": "trang 2", "trich": "Thông tư số 49/2026/TT-BNNMT ngày 30/10/2026"}]}
```

- `nhom`: `quoc_hoi` | `chinh_phu` (nghị định, nghị quyết CP, quyết định TTg) | `bo_truong`.
- `tinh_trang`: `da_ban_hanh` | `dang_trinh` | `dang_soan_thao`.
- Chỉ văn bản quy phạm pháp luật. Văn bản cá biệt (quyết định phê duyệt kế hoạch, đề án, chương trình…) **không** đưa vào; nếu đơn vị liệt kê lẫn thì ghi một `diem_kiem_tra` mức thấp.
- Văn bản nhiều đơn vị cùng nêu (một chủ trì, các đơn vị khác phối hợp) chỉ ghi **một lần**, `don_vi` là đơn vị chủ trì.
- Văn bản đơn vị ghi thiếu năm (`246/NĐ-CP`): ghi `so` đầy đủ nếu suy ra chắc chắn từ ngày ban hành, đồng thời giữ nguyên trích dẫn gốc trong `nguon`.

### `phep_tinh[]` – để script tính lại (Claude không tự cộng nhẩm)

Ghi mọi chỗ báo cáo có tổng và các thành phần, hoặc có tỉ lệ phần trăm:

```json
{"don_vi": "TSKN", "muc": "thi_hanh_xlvphc", "mo_ta": "Số quyết định xử phạt = Vùng I + Vùng V",
 "thanh_phan": [97, 44], "tong_ghi": 89,
 "nguon": [{"file": "...", "vi_tri": "trang 3", "trich": "đã ban hành 89 quyết định xử phạt vi phạm hành chính"}]}
```

```json
{"loai": "ti_le", "don_vi": "", "muc": "ra_soat", "mo_ta": "Tỉ lệ đã xử lý", "tu": 415, "mau": 443, "ti_le_ghi": 93.7, "nguon": [...]}
```

Script chỉ tạo điểm kiểm tra khi kết quả lệch.

### `diem_kiem_tra[]` – điều Claude phát hiện khi đọc mà script không tự tính được

```json
{"muc_do": "cao", "loai": "khong_khop", "don_vi": "CNTY", "muc": "to_chuc_phap_che",
 "van_de": "Báo cáo ghi người làm pháp chế 'không xác định số lượng cụ thể', biểu 18d ghi 55 kiêm nhiệm",
 "gia_tri_ghi": "không xác định", "gia_tri_doi_chieu": "55",
 "nguon": [{"file": "...", "vi_tri": "trang 5", "trich": "..."}, {"file": "...xlsx", "vi_tri": "sheet 18d_Phap che, dòng 8"}],
 "de_xuat": "Đề nghị Cục xác nhận số người làm công tác pháp chế"}
```

- `muc_do`: `cao` (sai số liệu đưa vào báo cáo Bộ), `trung_binh` (thiếu, mơ hồ, cần xác minh), `thap` (chính tả, định dạng).
- `loai`: `sai_so_hoc` | `khong_khop` | `thieu` | `dinh_dang` | `xac_minh` | `ho_so`.
- Không lặp lại điểm script đã tự phát hiện (ngày văn bản lệch, biểu cộng sai, số hiệu thiếu năm) – xem `kiem-tra.json` trước.
