# Cấu trúc tệp đặc tả

Ví dụ đầy đủ: `assets/vi-du-1949/van-ban.json`, `assets/vi-du-1949/bieu-mau.json`. Chép rồi sửa là nhanh nhất.

## 1. `van-ban.json` → `xuat_van_ban.py`

```json
{
  "co_quan": ["BỘ NÔNG NGHIỆP", "VÀ MÔI TRƯỜNG"],
  "van_ban": [
    {"ten_file": "01_Du thao QD va Ke hoach ….docx",
     "phan": [ {"kho": "doc", "khoi": [ … ]}, {"kho": "ngang", "khoi": [ … ]} ]}
  ]
}
```
Mỗi `phan` là một section mới (sang trang, đánh số trang lại từ 1, trang đầu không hiện số). `kho`: `doc` (A4 đứng, vùng chữ 16,5 cm) |
`ngang` (A4 ngang, 26,2 cm).

### Các khối (`loai`)
| loai | Trường | Ghi chú |
|---|---|---|
| `tieu_de` | `so`, `ngay`, `trich_yeu` [dòng], `co_quan` [dòng] (ghi đè chung), `co_quan_chu_quan` (bool), `co_chu_quan` (cỡ chữ dòng chủ quản), `rong_trai` (cm) | Bảng 2 cột tên cơ quan + quốc hiệu. Bỏ `so`, `ngay` cho đầu Kế hoạch |
| `giua` | `dong` [dòng], `dam`, `nghieng`, `co`, `truoc` (pt), `gach_duoi`, `rong_gach` | Dòng căn giữa (tên loại, trích yếu, "QUYẾT ĐỊNH:", Kính gửi) |
| `muc` | `text`, `thut` | Đề mục in đậm, giữ liền đoạn sau |
| `doan` | `text`, `dam`, `nghieng`, `co`, `can` (`giua`/`trai`), `thut` | Đoạn văn căn đều, thụt 1 cm |
| `bang` | `cot` [{`ten`, `rong` cm, `can`, `nghieng`, `co`}], `dong` [[ô…]], `co`, `ghi_chu`, `nhiem_vu` (bool) | Dòng 2 ô = dòng nhóm (gộp). `nhiem_vu: true` cho bảng Phụ lục để script kiểm tra |
| `ky` | `noi_nhan` [dòng], `chuc_vu` [dòng], `ten` | Nơi nhận + chữ ký |
| `trong` | `so` | Dòng trống |

Định dạng trong chữ: `**đậm**`, `__nghiêng__`, `[chỗ cần điền]` (tô vàng, được liệt kê khi chạy).

### Script tự kiểm tra
- LỖI (dừng): dòng bảng sai số ô; STT nhiệm vụ trùng; ngày không hợp lệ; câu "N nhiệm vụ" khác số nhiệm vụ trong bảng.
- CẢNH BÁO: "N nhóm" khác số nhóm; thời hạn đã qua so với `--hom-nay`; nhiệm vụ thiếu căn cứ.
- THÔNG TIN: số nhiệm vụ/nhóm; mốc ≤ 31 ngày; danh sách chỗ `[ … ]` từng file.

## 2. `bieu-mau.json` → `xuat_bieu_mau.py`

| Trường | Ý nghĩa |
|---|---|
| `ten_file` | Tên .xlsx |
| `tieu_de`, `tieu_de_huong_dan`, `nguon` | Tiêu đề biểu, tiêu đề sheet hướng dẫn, dòng "(Theo Phụ lục … Công văn số …)" |
| `thong_tin_dau` | Các dòng thông tin đơn vị/đầu mối (dòng bắt đầu bằng dấu cách = dòng con, chữ thường) |
| `nhan_bang` | Nhãn trước bảng ("3. Thống kê …") |
| `cot` | [{`ten`, `rong`}] – tiêu đề cột giữ nguyên văn biểu gốc; cột 1 STT, cột 2 tên nhóm |
| `dong` | [{`stt`, `ten`, `nhom`}] – `nhom: true` tô xám, không điền; `ten` bắt đầu `[` = đơn vị tự ghi tên |
| `danh_sach` | {"số cột": [giá trị]} – danh sách chọn (vẫn cho gõ khác) |
| `cot_ty_le` | [số cột] – định dạng %, ràng buộc 0–1 |
| `luu_y` | Ghi chú cuối biểu |
| `huong_dan` | Các dòng hướng dẫn (bắt đầu `!` = in đậm) |
| `vi_du` | Đúng số cột – một dòng ví dụ (giả định) |
| `tong_hop` | {`tieu_de`, `ghi_chu`, `so_dong`, `cot_don_vi`} – sheet tổng hợp; bỏ nếu không cần |
