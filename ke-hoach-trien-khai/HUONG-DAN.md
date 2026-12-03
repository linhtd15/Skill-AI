# Hướng dẫn sử dụng skill Kế hoạch triển khai

Skill `ke-hoach-trien-khai` giúp chuyên viên lập **bộ dự thảo Kế hoạch triển khai của Bộ Nông nghiệp và Môi trường** khi Bộ nhận một văn bản
cấp trên (quyết định phê duyệt đề án/chiến lược/chương trình của Thủ tướng, nghị quyết, chỉ thị của Chính phủ…) và công văn hướng dẫn
của bộ chủ trì.

Điểm chính: **trước khi viết, skill đọc hết văn bản nguồn** (kể cả PDF scan), trích các nhiệm vụ giao "các bộ", **đối chiếu chéo** để
tìm mốc thời hạn, phân công vênh nhau giữa các văn bản, báo các mốc gấp so với hôm nay, rồi **hỏi anh/chị** những điểm cần quyết định.

| Sản phẩm | Tên file | Dùng để |
|---|---|---|
| Quyết định + Kế hoạch + Phụ lục nhiệm vụ | `01_Du thao QD va Ke hoach….docx` | Trình ký. Phụ lục khổ ngang: nhiệm vụ, chủ trì, phối hợp, sản phẩm, thời hạn, căn cứ |
| Tờ trình | `02_Du thao To trinh.docx` | Trình Lãnh đạo Bộ kèm dự thảo |
| Phiếu rà soát nội bộ | `03_Phieu ra soat noi bo.docx` | **Không gửi kèm.** Điểm vênh giữa các văn bản, việc cần kiểm tra, mốc gấp |
| Công văn gửi bộ chủ trì | `04_Du thao CV cu dau moi….docx` | Cử đầu mối, thông báo Kế hoạch (khi hướng dẫn yêu cầu) |
| Công văn nội bộ | `05_Du thao CV noi bo….docx` | Đề nghị các đơn vị thuộc Bộ rà soát, điền biểu, cử đầu mối |
| Biểu mẫu Excel | `06_Bieu mau….xlsx` | Gửi các đơn vị điền (ô nền vàng); sheet Tổng hợp cho đơn vị đầu mối |

Chỗ chưa có thông tin (số, ngày, họ tên, điện thoại, email) được **tô vàng** trong Word để anh/chị điền.

---

## 1. Chuẩn bị (một lần)

Máy này đã cài đủ. Máy khác thì chạy:

```powershell
pip install -r "D:\Claude Code\.claude\skills\ke-hoach-trien-khai\requirements.txt"
```

Cần Microsoft Word/Excel (hoặc LibreOffice) để skill tự xuất PDF và kiểm tra trang in.

## 2. Thư mục nguồn

Một thư mục chứa văn bản gốc và văn bản hướng dẫn, có thể có thư mục con. Ví dụ:

```
D:\Sources Claude\Ke hoach trien khai cong viec\
├── 1949.pdf                      ← Quyết định của Thủ tướng (bản scan cũng được)
└── 9257_BTP_CNTT\                ← công văn hướng dẫn + phụ lục + kế hoạch của bộ chủ trì
```

Tên file không quan trọng (kể cả tên dạng mã số): skill nhận loại văn bản theo nội dung. PDF, Word (.docx), Excel đều đọc được;
file `.doc` cũ cần lưu lại thành `.docx`.
Kết quả mặc định ghi vào `<thư mục nguồn>\Ket qua\`.

## 3. Cách dùng

**Lượt 1 – gọi skill**
> Từ thư mục D:\Sources Claude\Ke hoach trien khai cong viec, rà soát và xây dựng Kế hoạch triển khai của Bộ

hoặc gõ `/ke-hoach-trien-khai D:\Sources Claude\Ke hoach trien khai cong viec`. Có thể nói thêm ngay từ đầu:
"đầu mối là Vụ Pháp chế", "chỉ cần Kế hoạch và Phụ lục", "làm luôn cả công văn cử đầu mối và biểu mẫu", "cứ làm, không cần hỏi".

**Lượt 2 – xem kết quả rà soát và trả lời câu hỏi.** Claude báo hồ sơ gồm những văn bản nào, các mốc của Bộ theo thời gian, các điểm
vênh giữa các văn bản, rồi hỏi tối đa 4 câu, mỗi câu có phương án khuyến nghị:
1. Hình thức ban hành (QĐ Bộ trưởng kèm Kế hoạch riêng / lồng ghép kế hoạch khác / chỉ nội dung Kế hoạch).
2. Đơn vị đầu mối của Bộ.
3. Phạm vi (chỉ nhiệm vụ giao các bộ / thêm nhiệm vụ chuyên ngành / kèm biểu mẫu / kèm công văn cử đầu mối).
4. Với mỗi mốc vênh: theo văn bản nào.

**Lượt 3 – nhận bộ file** trong `Ket qua\` và tóm tắt: phân công chính, mốc gấp, điểm vênh đã xử lý, chỗ anh/chị cần điền hoặc kiểm tra.

**Các lượt sau – sửa.** Nói thẳng yêu cầu, ví dụ:
- "Chuyển nhiệm vụ 12 sang Cục Kiểm soát TTHC làm chủ trì"
- "Thêm nhiệm vụ số hóa dữ liệu xử phạt VPHC cho các Cục chuyên ngành, hạn Quý IV/2027"
- "Đổi người ký thành Thứ trưởng Nguyễn Văn A", "Bỏ cột Căn cứ ở Phụ lục"
- "Soạn tiếp công văn cử đầu mối và biểu mẫu cho các đơn vị"
Claude sửa tệp đặc tả trong `Ket qua\_dac-ta\` và xuất lại. Nếu anh/chị đã sửa tay file Word, Claude sẽ hỏi trước khi ghi đè (hoặc
xuất thành bản mới).

## 4. Đọc sản phẩm

- **Phụ lục nhiệm vụ**: nhiệm vụ được nhóm theo La Mã (I, II…) và đánh số liên tục. Cột *Căn cứ* dẫn đúng mục giao việc cho các bộ trong
  văn bản gốc/hướng dẫn, để anh/chị đối chiếu nhanh. Có thể xóa cột này trước khi trình ký.
- **Phiếu rà soát nội bộ**: đọc **trước khi trình**. Gồm các điểm vênh và cách đã xử lý, các thông tin Claude không chắc (tên đơn vị, căn cứ
  chức năng nhiệm vụ của Bộ, mốc nội bộ tự đề xuất, nội dung để ngoài phạm vi) và các mốc gấp.
- **Mốc nội bộ** (đơn vị gửi đầu mối) được đặt sớm hơn hạn của bộ chủ trì 5–7 ngày; anh/chị điều chỉnh nếu cần.

## 5. Lưu ý

- Claude **không** gửi văn bản, email cho ai; trình ký, phát hành do chuyên viên làm.
- Hiểu biết của Claude về cơ cấu tổ chức, văn bản pháp luật có mốc thời gian: các điểm này luôn được đưa vào phiếu rà soát để kiểm tra.
- Không bịa số hiệu, ngày, họ tên: chỗ chưa biết luôn để `[…]` tô vàng.
- Khi văn bản nguồn ghi mốc khác nhau, Claude không tự chọn mà hỏi anh/chị. Khuyến nghị mặc định là theo văn bản có giá trị pháp lý cao hơn.

## 6. Ví dụ có sẵn

`assets\vi-du-1949\` chứa đặc tả của lần làm thật: Kế hoạch triển khai QĐ 1949/QĐ-TTg (Đề án CSDL lớn về pháp luật) theo CV 9257/BTP-CNTT,
gồm 21 nhiệm vụ / 8 nhóm, Tờ trình, phiếu rà soát, 2 công văn và biểu mẫu Danh mục dữ liệu pháp luật.

## 7. Khi gặp sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| "không ghi được … file đang mở trong Word/Excel" | Đóng file rồi bảo Claude chạy lại |
| Báo "PDF SCAN" | Bình thường: Claude đọc ảnh từng trang. Bản scan mờ thì nên bổ sung bản điện tử |
| Thiếu thư viện Python | Chạy lệnh ở mục 1 |
| Chữ tiếng Việt lỗi trong cửa sổ lệnh | Không ảnh hưởng file kết quả; skill đọc qua tệp UTF-8 |
| Skill làm sai một điểm lặp lại | Nói với Claude "ghi lỗi này vào skill": lỗi được thêm vào `references\loi-da-gap.md` để lần sau tránh |
