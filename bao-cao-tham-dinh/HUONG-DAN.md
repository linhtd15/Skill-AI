# Hướng dẫn sử dụng skill Báo cáo thẩm định

Skill `bao-cao-tham-dinh` giúp chuyên viên Vụ Pháp chế lập **dự thảo báo cáo thẩm định** dự thảo thông tư (và nghị định, quyết định, luật
do Bộ chủ trì) từ thư mục hồ sơ đơn vị gửi thẩm định.

Điểm chính: **trước khi viết, skill kiểm kê hồ sơ** – báo đã có gì, còn thiếu gì, thiếu thì báo cáo chưa làm được phần nào – và tự dò các
sai lệch giữa các tài liệu trong hồ sơ. Anh/chị quyết định bổ sung hay cho làm tiếp.

| Sản phẩm | Tên file | Dùng để |
|---|---|---|
| Báo cáo kiểm kê hồ sơ | `kiem-ke-ho-so.md` | Xem hồ sơ đủ/thiếu, file trùng, bản dự thảo khác nhau, mâu thuẫn giữa tài liệu |
| Dự thảo báo cáo thẩm định | `Bao-cao-tham-dinh-<tên>.docx` | Sửa tiếp, trình ký. Đúng mẫu BCTĐ-PC, có chú thích cuối trang. Chỗ chưa có thông tin **tô vàng** |
| Phiếu rà soát nội bộ | `Phieu-ra-soat-noi-bo-<tên>.docx` | **Không gửi kèm.** Từng ý: căn cứ, mức độ, mức tin cậy, việc cần kiểm tra; mâu thuẫn hồ sơ; câu hỏi xin ý kiến lãnh đạo; kết quả tự kiểm tra |
| Bảng theo dõi tiếp thu | `Bang-theo-doi-tiep-thu-<tên>.docx` | Gửi đơn vị soạn thảo điền tiếp thu/giải trình (nếu cần) |

---

## 1. Chuẩn bị (một lần)

Máy này đã cài đủ. Máy khác thì chạy:

```powershell
pip install -r "D:\Claude Code\.claude\skills\bao-cao-tham-dinh\requirements.txt"
```

Thư viện chung (không bắt buộc, càng đủ càng tốt): `D:\Claude Code\bao-cao-tham-dinh\thu-vien-chung\`

| Tài liệu | Vì sao |
|---|---|
| Luật Ban hành VBQPPL 2025, Nghị định 78/2025/NĐ-CP (và văn bản sửa đổi) | Ý về nội dung thẩm định, hồ sơ, hiệu lực có căn cứ chắc chắn |
| Quy chế công tác pháp chế của Bộ (QĐ 4479/QĐ-BNNMT) | Trình tự, thành phần hồ sơ trong Bộ |
| Nghị định chức năng, nhiệm vụ của Bộ hiện hành | Kiểm tra nhiệm vụ giao cho các Cục, Vụ |
| Các báo cáo thẩm định Vụ đã ban hành | Giữ văn phong và quan điểm thống nhất |
| Văn bản khung chuyên ngành hay gặp (ví dụ QĐ 1805/QĐ-BNNMT về khung dữ liệu) | Đối chiếu tính thống nhất |

## 2. Thư mục hồ sơ

Dùng nguyên thư mục đơn vị gửi (có thư mục con cũng được), ví dụ `D:\Sources Claude\bao cao tham dinh\Ho so tham dinh`.
Nên có thêm: **công văn đề nghị thẩm định**, **giấy mời và ghi chép/biên bản cuộc họp thẩm định**, các văn bản căn cứ chính.
Tên file không quan trọng – skill nhận loại tài liệu theo nội dung. PDF scan (không có lớp chữ) và file `.doc` cũ sẽ được báo để xử lý.

## 3. Cách dùng

**Lượt 1 – gọi skill**
> Lập báo cáo thẩm định hồ sơ trong thư mục D:\Sources Claude\bao cao tham dinh\Ho so tham dinh

hoặc `/bao-cao-tham-dinh D:\...\Ho so tham dinh`. Có thể nói thêm: "đã họp ngày 01/12, ý kiến đại biểu như sau: …", "bản rút gọn",
"cứ làm luôn, không cần hỏi bổ sung", "người ký là …".

**Lượt 2 – xem kiểm kê và trả lời**: Claude báo dự thảo nào được dùng (hỏi nếu có nhiều bản khác nhau), đã có / còn thiếu, các mâu thuẫn đã xác minh,
và hỏi: bổ sung rồi chạy lại, hay làm tiếp.

**Lượt 3 – nhận 3 file Word** trong thư mục kết quả và tóm tắt kết luận, ý chính, việc anh/chị cần kiểm tra.

## 4. Đọc sản phẩm

**Báo cáo thẩm định** theo mẫu 35/BCTĐ-PC: I. Một số vấn đề chung (7 nhóm: sự cần thiết; phạm vi, đối tượng; đường lối; hợp hiến, hợp pháp,
thống nhất, điều ước; TTHC, KHCN-CĐS; nguồn lực, phân cấp; ngôn ngữ, thể thức, trình tự) – II. Một số vấn đề cụ thể (hồ sơ; nội dung theo điều) –
III. Kết luận. Chỗ tô vàng là thông tin cần điền.

**Phiếu rà soát nội bộ** – đọc kỹ cột *Tin cậy*:
- *cao*: thấy trực tiếp trong hồ sơ → kiểm nhanh là dùng được.
- *trung bình*: có căn cứ nhưng là suy luận/đề xuất → cân nhắc giữ hay bỏ.
- *thấp* (chữ đỏ): dựa hiểu biết chung, văn bản không có trong hồ sơ → **bắt buộc kiểm tra** theo cột *Việc cần làm*.

**Skill tự kiểm tra** (không đạt thì không xuất file): câu trích nguyên văn phải có thật trong hồ sơ; điều/khoản/điểm dẫn phải có trong dự thảo;
báo cáo không được nói "chưa có Tờ trình/bản tổng hợp…" khi hồ sơ có; mỗi ý phải có căn cứ và mức tin cậy.
Cảnh báo thêm: số hiệu văn bản không có trong hồ sơ hoặc ghi ngày khác hồ sơ, kính gửi sai đơn vị chủ trì, trích yếu sai tên dự thảo, thiếu đề mục, lặp từ, lỗi gõ hay gặp.

## 5. Sửa và chạy lại
Nói bằng lời thường: "bỏ ý về mã miền", "rút gọn phần II", "đổi kết luận thành chưa đủ điều kiện", "thêm ý kiến của Cục Thống kê tại cuộc họp: …",
"tôi vừa bổ sung công văn đề nghị thẩm định". Nếu đã sửa tay file Word, hãy nói trước để Claude xuất ra file mới.

## 6. Giới hạn
- Hiểu biết pháp luật của Claude có mốc thời gian; văn bản mới phải có file trong hồ sơ/thư viện mới đối chiếu được.
- Không đọc được mã QR, bản scan chưa nhận dạng chữ, file `.doc`.
- Claude không quyết định quan điểm của Vụ về vấn đề chính sách (hình thức văn bản, tách phụ lục…): chỉ nêu vấn đề, phương án, câu hỏi.
- Claude không gửi văn bản, email. Trình ký, phát hành do chuyên viên làm.
