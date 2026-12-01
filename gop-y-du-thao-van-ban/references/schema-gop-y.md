# Cấu trúc `gop-y.json`

Claude viết file này vào thư mục kết quả (`<ho_so>/ket-qua/gop-y.json`), rồi chạy `xuat_word.py`.
Chữ trong các trường văn bản hỗ trợ: `**đậm**`, `__nghiêng__`, `[CẦN BỔ SUNG: ...]` (tô vàng trong Word).

```json
{
  "ten_file": "ND dang ky BPBD",
  "co_quan_ban_hanh": ["BỘ NÔNG NGHIỆP VÀ MÔI TRƯỜNG"],
  "ky_hieu": "BNNMT-PC",
  "trich_yeu": "V/v góp ý dự thảo Nghị định về đăng ký biện pháp bảo đảm",
  "dia_danh_ngay": "Hà Nội, ngày      tháng      năm 2026",
  "kinh_gui": ["Cục Đăng ký giao dịch bảo đảm và Bồi thường nhà nước, Bộ Tư pháp"],
  "mo_dau": "Ngày 23 tháng 10 năm 2026, Cục ... có Công văn số 1237/... đề nghị góp ý dự thảo ... Sau khi nghiên cứu, Bộ Nông nghiệp và Môi trường (Vụ Pháp chế) có ý kiến như sau:",
  "muc": [
    {
      "tieu_de": "1. Về căn cứ ban hành",
      "dan_y": "(tùy chọn) đoạn dẫn trước các ý của mục",
      "y": [
        {
          "noi_dung": "a) Dự thảo quy định riêng Mục 3 Chương II ... Đề nghị bổ sung Luật ... vào căn cứ ban hành.",
          "dieu_khoan": ["Mục 3 Chương II", "khoản 2 Điều 66"],
          "trich_dan": ["Luật Tài nguyên, môi trường biển và hải đảo số …/2026/QH16"],
          "can_cu": "Phần căn cứ của dự thảo; khoản 2 Điều 66 dự thảo",
          "muc_tin_cay": "cao",
          "viec_can_lam": ""
        }
      ]
    }
  ],
  "ket": "Trên đây là ý kiến của Bộ Nông nghiệp và Môi trường, trân trọng gửi Quý Cục nghiên cứu, tổng hợp./.",
  "noi_nhan": ["- Như trên;", "- Bộ trưởng (để báo cáo);", "- Vụ trưởng (để báo cáo);", "- Lưu: VT, PC."],
  "ky": {"quyen_han": ["TL. BỘ TRƯỞNG", "KT. VỤ TRƯỞNG VỤ PHÁP CHẾ", "PHÓ VỤ TRƯỞNG"], "nguoi_ky": ""},
  "ghi_chu_noi_bo": {
    "chua_lam_duoc": ["Chưa đối chiếu được nội dung Luật Đất đai (sửa đổi) vì chưa có văn bản."],
    "van_de_can_xin_y_kien": ["Bộ có đồng ý chuyển thẩm quyền đăng ký rừng trồng sang Bộ Tư pháp không?"],
    "khac": ["So với văn bản Vụ đã gửi trước đây: ..."]
  }
}
```

## Ý nghĩa các trường của một ý

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `noi_dung` | Có | Lời văn đưa vào công văn, mở đầu bằng `a)`, `b)` hoặc `-` |
| `dieu_khoan` | Nên có | Điều, khoản dự thảo mà ý này nói tới. Script kiểm tra số điều, số khoản có thật |
| `trich_dan` | Nên có | Câu chép **nguyên văn** từ dự thảo/tờ trình/công văn (copy từ file .txt, ngắn). Script chặn xuất nếu không tìm thấy |
| `can_cu` | Có | Ý dựa vào đâu: điều nào của dự thảo, tờ trình, văn bản luật nào trong hồ sơ, hay "hiểu biết chung (chưa có văn bản trong hồ sơ)" |
| `muc_tin_cay` | Có | `cao` / `trung bình` / `thấp` – xem quy tắc dưới |
| `viec_can_lam` | Bắt buộc nếu `thấp` | Chuyên viên cần kiểm tra gì, hỏi ai |

## Quy tắc mức tin cậy

- **cao**: sự việc nhìn thấy trực tiếp trong hồ sơ (mâu thuẫn trong dự thảo, thiếu căn cứ, dẫn chiếu sai, tên cơ quan sai, lỗi chính tả).
- **trung bình**: có căn cứ trong hồ sơ nhưng cần suy luận hoặc là đề xuất chính sách (phương án, đề nghị cân nhắc).
- **thấp**: dựa vào hiểu biết chung của Claude về pháp luật mà văn bản đó không có trong hồ sơ, hoặc văn bản có thể đã sửa đổi.
