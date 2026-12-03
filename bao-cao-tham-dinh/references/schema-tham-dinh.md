# Cấu trúc `tham-dinh.json`

Claude viết file này vào thư mục kết quả, rồi chạy `xuat_word.py`. Chữ hỗ trợ: `**đậm**`, `__nghiêng__`, `[^1]` (chú thích cuối trang),
`[CẦN BỔ SUNG: …]`, `[CẦN KIỂM TRA: …]` (tô vàng).

```json
{
  "ten_file": "TT-CSDL-thong-ke",
  "co_quan_chu_quan": "BỘ NÔNG NGHIỆP VÀ MÔI TRƯỜNG",
  "co_quan": "VỤ PHÁP CHẾ",
  "ky_hieu": "BCTĐ-PC",
  "ten_loai": "BÁO CÁO THẨM ĐỊNH",
  "dia_danh_ngay": "Hà Nội, ngày      tháng 12 năm 2026",
  "trich_yeu": "Dự thảo Thông tư quy định Kiến trúc dữ liệu, … ngành nông nghiệp và môi trường",
  "kinh_gui": "Cục Chuyển đổi số",
  "mo_dau": ["Thực hiện Luật … hồ sơ gửi thẩm định[^1] và kết quả cuộc họp ngày 01/12/2026[^2], Vụ Pháp chế có ý kiến … như sau:"],
  "chu_thich": {"1": "Gồm: (1) …", "2": "Theo Giấy mời họp …"},
  "than": [
    {"cap": 1, "tieu_de": "I. VỀ MỘT SỐ VẤN ĐỀ CHUNG"},
    {"cap": 2, "tieu_de": "1. Sự cần thiết ban hành văn bản"},
    {"doan": "Đoạn văn thường (không mã) – chỉ được kiểm câu chữ."},
    {"doan": "- Điều 11 khoản 5 điểm b dự thảo quy định … Đề nghị …",
     "ma": "TĐ-12",
     "dieu_khoan": ["điểm b khoản 5 Điều 11"],
     "trich_dan": ["Bộ trưởng quyết định theo đề nghị của Cục Chuyển đổi số"],
     "can_cu": "Điều 11 dự thảo; nguyên tắc VBQPPL chỉ sửa đổi bằng VBQPPL (Luật BHVBQPPL 2025 – chưa có toàn văn trong hồ sơ)",
     "muc_do": "Cao", "de_xuat": "Sửa", "muc_tin_cay": "trung bình",
     "tom_tat": "Bỏ/viết lại điểm b khoản 5 Điều 11: bổ sung bảng, trường phải bằng văn bản sửa đổi.",
     "viec_can_lam": ""}
  ],
  "ket_luan_huong": "du_dieu_kien_sau_tiep_thu",
  "noi_nhan": ["- Như trên;", "- Bộ trưởng (để báo cáo);", "- Lưu: PC."],
  "ky": {"quyen_han": ["KT. VỤ TRƯỞNG", "PHÓ VỤ TRƯỞNG"], "nguoi_ky": ""},
  "noi_bo": {
    "mau_thuan_ho_so": ["Tờ trình ghi 87 ý kiến của 20 đơn vị; Bản tổng hợp 7.2 ghi 84 ý kiến của 17 đơn vị (+3 nhất trí)."],
    "can_xin_y_kien": ["Có kiến nghị tách phụ lục kỹ thuật sang quyết định không (đồng bộ với quan điểm tại 35/BCTĐ-PC)?"],
    "gioi_han": ["Chưa có toàn văn Luật BHVBQPPL 2025 – các ý về thẩm quyền để mức tin cậy thấp."],
    "khac": []
  }
}
```

## Khối trong `than`
| Khối | Trường |
|---|---|
| Đề mục | `cap` (1: I., II.; 2: 1., 2.; 3: 4.1., a); 4: ý in nghiêng), `tieu_de` |
| Đoạn văn | `doan` |
| Ý thẩm định | `doan` + `ma` (TĐ-01, TĐ-02 … liên tục, không trùng) + các trường dưới |

## Trường của ý thẩm định
| Trường | Bắt buộc | Script kiểm tra |
|---|---|---|
| `ma` | Có | Không trùng |
| `can_cu` | Có | Không rỗng. Ghi rõ: tài liệu nào trong hồ sơ, hay "hiểu biết chung (không có văn bản trong hồ sơ)" |
| `muc_tin_cay` | Có | cao / trung bình / thấp; thấp ⇒ bắt buộc `viec_can_lam` |
| `dieu_khoan` | Nên có | Điều/khoản/điểm/Phụ lục phải tồn tại trong dự thảo → không thì **LỖI** |
| `trich_dan` | Nên có | Câu chép nguyên văn (từ file .txt) phải tìm thấy trong hồ sơ → không thì **LỖI** |
| `muc_do`, `de_xuat` | Nên có | Giá trị trong danh sách chuẩn; dùng cho phiếu nội bộ, bảng theo dõi và kiểm tra kết luận |
| `tom_tat` | Nên có | Một câu, đưa vào phiếu nội bộ và bảng theo dõi tiếp thu |
| `viec_can_lam` | Khi tin cậy thấp | Chuyên viên phải tra gì, hỏi ai |

Ý có `de_xuat` = "Giữ nguyên" không đưa vào bảng theo dõi tiếp thu. Đoạn văn thường có thể gắn `trich_dan`/`dieu_khoan` để được kiểm tra.

## Script còn kiểm tra
- Báo cáo nói "chưa có / thiếu <Tờ trình, Bản so sánh, Bản tổng hợp …>" trong khi kiểm kê thấy có → **LỖI**.
- Số hiệu văn bản trong báo cáo không có trong hồ sơ → cảnh báo; có nhưng ghi ngày khác hồ sơ → cảnh báo.
- Kính gửi khác đơn vị chủ trì; trích yếu không chứa đúng tên dự thảo; thiếu đề mục của 7 nhóm, II, III.
- Chú thích `[^n]` chưa có nội dung; lặp từ; lỗi hay gặp; đoạn cuối thiếu "./."; kết luận "đủ điều kiện" khi còn ý mức Cao.
