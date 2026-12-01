# Khung báo cáo cấp Bộ và cách chuyển nội dung từ báo cáo đơn vị

Rút ra từ Báo cáo tổng kết công tác tư pháp năm 2026 của Bộ Nông nghiệp và Môi trường (mẫu đầu ra), gửi Bộ Tư pháp. Khi có đề cương mới của Bộ Tư pháp thì theo đề cương mới; khung này là mặc định.

## Phần đầu (script tự dựng, Claude không viết vào bao-cao.md)

Cơ quan ban hành, số ký hiệu `/BC-BNNMT`, địa danh ngày tháng, tên loại BÁO CÁO, trích yếu, "Kính gửi: Bộ Tư pháp", nơi nhận, chữ ký: lấy từ `cau-hinh.xlsx`.

## Đoạn mở đầu

> Thực hiện {cv_bo_tu_phap} về việc báo cáo công tác tư pháp năm {N} và nhiệm vụ, giải pháp công tác tư pháp năm {N+1}, {Bộ} báo cáo kết quả công tác tư pháp năm {N} và nhiệm vụ, giải pháp công tác năm {N+1} của Bộ như sau:

## Bố cục và nguồn nội dung

Cột **Nguồn** cho biết phần nào lấy từ báo cáo đơn vị, phần nào chỉ Vụ Pháp chế có (để `[CẦN BỔ SUNG: ...]` nếu không có tài liệu).

| Đề mục báo cáo Bộ | Lấy từ mục đơn vị | Nguồn |
|---|---|---|
| **I. KẾT QUẢ CÔNG TÁC TƯ PHÁP NĂM N** | | |
| 1. Công tác chỉ đạo, điều hành | `chi_dao` | Chủ yếu Vụ: kế hoạch của Bộ (QĐ số…/QĐ-BNNMT), văn bản chỉ đạo, kết luận của Đảng ủy Bộ. Từ đơn vị: một câu tổng hợp "các Cục đã ban hành kế hoạch hoặc lồng ghép…" |
| 2. Xây dựng VBQPPL (a. Quốc hội; b. Chính phủ, TTg; c. Bộ trưởng) | `xay_dung` | Số tổng theo Chương trình công tác của Bộ: Vụ. Danh mục văn bản: tổng hợp từ đơn vị (`van_ban_qppl`) → Phụ lục |
| 3. Rà soát VBQPPL (tháo gỡ vướng mắc; tổng rà soát; tinh gọn) | `ra_soat` | Số tổng của Bộ: Vụ. Từ đơn vị: số văn bản đã rà soát, kiến nghị xử lý |
| 4. Kiểm soát thủ tục hành chính | (không có ở đơn vị) | Vụ / Văn phòng Bộ |
| 5. Kiểm tra, xử lý VBQPPL (a. tự kiểm tra; b. giúp CP, TTg tự kiểm tra; c. kiểm tra theo thẩm quyền) | `kiem_tra` | Từ đơn vị: số văn bản tự kiểm tra. Kiểm tra theo thẩm quyền: Vụ |
| 6. Tổ chức thi hành pháp luật, theo dõi THPL; quản lý XLVPHC | `thi_hanh_xlvphc` | Kế hoạch, kiểm tra của Bộ: Vụ. Từ đơn vị: hoạt động kiểm tra, số quyết định xử phạt, tiền phạt (tổng hợp có chọn lọc) |
| 7. Phổ biến, giáo dục pháp luật (cấp Bộ; tại các đơn vị: gạch đầu dòng theo từng Cục) | `pbgdpl` + biểu 04d | Cấp Bộ: Vụ. Mỗi Cục một gạch đầu dòng "- Cục …: …" tóm tắt số hội nghị, lượt người, địa bàn |
| 8. Hợp nhất, pháp điển, hệ thống hóa | `hop_nhat_phap_dien` | Tổng số VBHN, đề mục pháp điển: Vụ. Đơn vị: số VBHN đã trình |
| 9. Giám định tư pháp (theo lĩnh vực; theo cấp trưng cầu; đã kết luận / đang thực hiện) | `giam_dinh` + biểu 12d | Từ đơn vị và biểu 12d. Đối chiếu tổng với số liệu Vụ đang theo dõi |
| 10. Hợp tác quốc tế về pháp luật | `htqt` | Đơn vị + Vụ Hợp tác quốc tế |
| 11. Hỗ trợ pháp lý cho doanh nghiệp | `ho_tro_dn` | Số phản ánh, kiến nghị trên Hệ thống: Vụ. Đơn vị: số tiếp nhận/đã xử lý |
| 12. Bồi thường nhà nước | `boi_thuong` | Đơn vị; thường "không phát sinh" |
| 13. Kiện toàn tổ chức pháp chế | `to_chuc_phap_che` + biểu 18d | Danh sách Cục có tổ chức pháp chế: Vụ (đối chiếu biểu 18d) |
| 14. Đánh giá chung (a. kết quả nổi bật; b. khó khăn, vướng mắc theo từng lĩnh vực) | `danh_gia`, `kien_nghi` | Gom khó khăn trùng lặp của nhiều đơn vị thành một ý chung; vướng mắc cụ thể (ví dụ quy định chuyển tiếp giám định) giữ chi tiết |
| **II. NHIỆM VỤ, GIẢI PHÁP CÔNG TÁC TƯ PHÁP NĂM N+1** | | |
| 1. Nhiệm vụ (a. Xây dựng VBQPPL; b. Kiểm tra, rà soát, HTH, HN, PĐ; c. PBGDPL; d. KSTTHC) | `ke_hoach` | Gộp kế hoạch đơn vị; dự án luật năm N+1 nêu tên cụ thể |
| 2. Giải pháp tổ chức thực hiện | `ke_hoach` | Viết chung 4–6 gạch đầu dòng |
| **III. ĐỀ XUẤT, KIẾN NGHỊ** (1. với Chính phủ, TTg; 2. với bộ, ngành, địa phương: a. Bộ Tư pháp; b. Bộ Tài chính; c. UBND tỉnh) | `kien_nghi` | Chỉ đưa kiến nghị **thuộc thẩm quyền cơ quan nhận**. Kiến nghị đơn vị gửi Vụ/Bộ (nội bộ) không đưa lên Bộ Tư pháp; liệt kê ở cuối phần trả lời cho chuyên viên |

Câu kết: "Trên đây là Báo cáo kết quả công tác tư pháp năm N và nhiệm vụ, giải pháp công tác năm N+1 của {Bộ}, trân trọng kính gửi Bộ Tư pháp tổng hợp./."

## Văn phong (quan sát từ mẫu)

- Ngôi thứ ba: "Bộ", "Bộ Nông nghiệp và Môi trường", "các đơn vị thuộc Bộ", "Cục …". Không dùng "chúng tôi".
- Số đếm dưới 10 viết 2 chữ số: "08 Thông tư", "03 Nghị định". Tỉ lệ: "415/443 nội dung (đạt 93,7%)".
- Văn bản nêu đầy đủ lần đầu: "Thông tư số 21/2026/TT-BNNMT ngày 24/4/2026 quy định chi tiết…". Lần sau có thể rút gọn.
- Liệt kê dài: dùng (1), (2), (3) trong câu hoặc gạch đầu dòng "-", cấp dưới "+".
- Chi tiết dài (danh sách tỉnh, danh sách văn bản, nội dung đang xử lý) đưa xuống **chú thích cuối trang** `[^n]`.
- Không tô hồng: kết quả nêu bằng số; hạn chế nêu cụ thể nguyên nhân.
- Tên đề mục cấp 1 viết IN HOA, có số La Mã; cấp 2 số Ả Rập; cấp 3 a), b), c), d), đ).

## Viết `bao-cao.md`

```
## I. KẾT QUẢ CÔNG TÁC TƯ PHÁP NĂM 2026
### 1. Công tác chỉ đạo, điều hành
Đoạn văn… [^1]
#### a) Văn bản thuộc thẩm quyền của Quốc hội
- Gạch đầu dòng…
+ Ý cấp dưới…
[^1]: Nội dung chú thích.
```

- Mỗi dòng không trống là một đoạn. Không xuống dòng giữa câu.
- Số liệu chỉ có một nguồn đơn vị đã kiểm, hoặc còn nghi vấn: bọc `==…==` để tô vàng, kèm điểm kiểm tra tương ứng.
- Chỗ cần số liệu của Vụ: `[CẦN BỔ SUNG: tổng số thông tư Bộ ban hành năm 2026 – Vụ Pháp chế]`.
- Không chép số liệu của báo cáo năm trước sang năm nay. Báo cáo năm trước chỉ dùng làm khuôn văn phong và bố cục.
