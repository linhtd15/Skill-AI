# Hướng dẫn sử dụng skill góp ý dự thảo văn bản

Skill `gop-y-du-thao-van-ban` giúp chuyên viên Vụ Pháp chế soạn **dự thảo công văn góp ý** khi bộ, ngành khác gửi dự thảo
luật, nghị định, thông tư... xin ý kiến Bộ Nông nghiệp và Môi trường.

Điểm khác của skill: **trước khi góp ý, skill kiểm tra hồ sơ và báo còn thiếu tài liệu gì**, nếu thiếu thì bản góp ý
sẽ không làm được phần nào. Anh/chị quyết định bổ sung hay cho làm tiếp.

| Sản phẩm | Tên file | Dùng để |
|---|---|---|
| Báo cáo kiểm kê dữ liệu | `kiem-ke-du-lieu.md` | Xem hồ sơ đã có gì, thiếu gì, thiếu thì ảnh hưởng gì |
| Dự thảo công văn góp ý | `Cong-van-gop-y-<tên>.docx` | Sửa tiếp trong Word, trình ký. Chỗ chưa có thông tin **tô vàng** |
| Ghi chú nội bộ | `Ghi-chu-noi-bo-<tên>.docx` | **Không gửi kèm.** Mức tin cậy từng ý, dữ liệu thiếu, việc cần kiểm tra, vấn đề cần xin ý kiến, kết quả tự kiểm tra |

Tất cả nằm trong thư mục `ket-qua` bên trong thư mục hồ sơ.

---

## 1. Chuẩn bị (làm một lần)

### 1.1. Máy tính
Máy này đã đủ. Nếu chuyển sang máy khác, mở PowerShell và chạy:

```powershell
pip install -r "D:\Claude Code\.claude\skills\gop-y-du-thao-van-ban\requirements.txt"
```

### 1.2. Thư viện chung (dùng lại cho mọi lần góp ý)

Tạo thư mục `D:\Claude Code\gop-y-du-thao\thu-vien-chung\` và bỏ vào (càng đủ càng tốt, không bắt buộc):

| Tài liệu | Vì sao cần |
|---|---|
| Luật Ban hành văn bản quy phạm pháp luật (bản hiện hành) và nghị định hướng dẫn | Góp ý về trình tự, thẩm quyền, kỹ thuật soạn thảo có căn cứ |
| Nghị định quy định chức năng, nhiệm vụ của Bộ NN&MT | Kiểm tra nhiệm vụ dự thảo giao cho Bộ có đúng chức năng không |
| Các luật chuyên ngành hay gặp (Đất đai, Bảo vệ môi trường, Tài nguyên nước, Lâm nghiệp, Thủy sản...), **bản mới nhất** | Đối chiếu tính thống nhất. Luật thông qua gần đây Claude chưa biết nội dung, phải có file |
| 3–5 công văn góp ý Vụ đã gửi, cả loại ngắn và loại chi tiết | Claude bám văn phong, cách ký, nơi nhận của Vụ |
| File `quy-tac.docx` (hoặc `.md`) ghi quy ước riêng | Ví dụ: "Dự thảo nghị định gửi Bộ thì Thứ trưởng ký", "Nếu các Cục đã góp ý riêng thì Vụ góp ý ngắn", "Luôn gửi Cục Quản lý đất đai để biết" |

Tên file không quan trọng, skill tự nhận biết loại tài liệu theo nội dung. File PDF phải có lớp chữ (PDF ký số là được);
bản scan sẽ bị báo "cần nhận dạng chữ".

### 1.3. Thư mục hồ sơ cho từng vụ việc

Mỗi lần có công văn xin ý kiến, tạo một thư mục riêng và bỏ vào:

```
D:\Claude Code\gop-y-du-thao\2026-11-ND-dang-ky-BPBD\
├── CV xin y kien.pdf          ← công văn xin ý kiến (bắt buộc nên có)
├── Du thao Nghi dinh.docx     ← dự thảo (BẮT BUỘC)
├── To trinh.docx              ← tờ trình
├── Bang so sanh.docx          ← nếu có
├── Bao cao danh gia tac dong.pdf
├── Y kien Cuc QLDD.pdf        ← ý kiến các Cục thuộc Bộ (nếu đã lấy)
└── Luat Dat dai 2026.docx     ← luật chuyên ngành liên quan riêng vụ việc này
```

Không cần chia thư mục con. Thư mục cũ của anh/chị (ví dụ `D:\Sources Claude\du lieu gop y`) dùng được ngay.

**Mẹo:** công văn hay gửi hồ sơ qua **mã QR**. Claude không quét được QR. Hãy quét bằng điện thoại, tải hết tài liệu về thư mục hồ sơ.

---

## 2. Cách dùng

### Lượt 1 – Gọi skill

Gõ vào khung chat của Claude, ví dụ:

> Góp ý dự thảo Nghị định trong thư mục D:\Claude Code\gop-y-du-thao\2026-11-ND-dang-ky-BPBD

hoặc ngắn gọn:

> /gop-y-du-thao-van-ban D:\Sources Claude\du lieu gop y

Có thể nói thêm yêu cầu riêng ngay từ đầu:
- "...góp ý ngắn, chỉ ý chung" hoặc "...góp ý chi tiết theo điều"
- "...tập trung phần đất đai và khu vực biển"
- "...người ký là Thứ trưởng"
- "...cứ làm luôn, không cần hỏi bổ sung" (bỏ qua bước dừng hỏi)

### Lượt 2 – Xem báo cáo dữ liệu và quyết định

Claude trả về bảng gồm:
- **Thông tin công văn:** cơ quan gửi, số, ngày, phạm vi được hỏi, **hạn trả lời**.
- **Đã có:** từng file và loại tài liệu Claude nhận ra.
- **Còn thiếu:** mỗi dòng ghi rõ *nếu thiếu thì bản góp ý chưa làm được gì*, ví dụ:

| Mức | Dữ liệu thiếu | Nếu thiếu thì |
|---|---|---|
| Rất nên có | Luật Đất đai (bản mới nhất, kể cả luật sửa đổi vừa thông qua) | Không đối chiếu được quy định về đất đai; ý liên quan ghi mức tin cậy thấp |
| Rất nên có | Tài liệu qua mã QR | Các tài liệu đó coi như không có |
| Nên có | Ý kiến các Cục | Vấn đề chính sách chỉ nêu được câu hỏi, chưa nêu được quan điểm của Bộ |

Anh/chị trả lời một trong hai:
- **"Tôi đã bổ sung file, chạy lại"** – sau khi chép thêm file vào thư mục hồ sơ. Claude kiểm kê lại.
- **"Làm tiếp"** – Claude góp ý với những gì đang có, và ghi rõ giới hạn trong ghi chú nội bộ.

### Lượt 3 – Nhận sản phẩm

Claude báo đường dẫn 2 file Word và tóm tắt các ý chính. Mở thư mục `ket-qua` để xem.

---

## 3. Đọc và dùng sản phẩm

### Công văn góp ý
- Đúng thể thức Nghị định 30/2020: khổ A4, Times New Roman 14, quốc hiệu, số ký hiệu `/BNNMT-PC`, nơi nhận, chữ ký.
- Ý được chia mục `1. Về ...`, trong mục là `a)`, `b)`; ý quan trọng với Bộ đặt trước.
- **Chỗ tô vàng `[CẦN BỔ SUNG: ...]`**: thông tin Claude không có, anh/chị điền.
- Họ tên người ký để trống.

### Ghi chú nội bộ (không gửi kèm)
1. Thông tin công văn đến, hạn trả lời.
2. **Bảng mức tin cậy** từng ý:
   - *cao*: thấy trực tiếp trong hồ sơ (mâu thuẫn, thiếu căn cứ, dẫn chiếu sai) → kiểm tra nhanh là dùng được.
   - *trung bình*: có căn cứ nhưng là suy luận/đề xuất → cân nhắc có giữ không.
   - *thấp*: dựa vào hiểu biết chung, văn bản không có trong hồ sơ → **bắt buộc kiểm tra**, cột "Việc cần làm" ghi phải tra gì.
3. Dữ liệu còn thiếu và bản góp ý chưa làm được gì.
4. Vấn đề cần xin ý kiến lãnh đạo hoặc các Cục (ví dụ: Bộ có đồng ý chuyển thẩm quyền không).
5. Kết quả tự kiểm tra: tên cơ quan nhận có khớp công văn đến không, lặp từ, chính tả.

### Skill tự kiểm tra những gì
- Mọi câu trích nguyên văn trong góp ý **phải có thật** trong hồ sơ; không có thì không xuất file.
- "Điều 70", "khoản 9 Điều 20"... mà dự thảo không có thì không xuất file.
- Tên cơ quan nhận phải khớp nguyên văn công văn đến (lỗi hay gặp: thiếu chữ "Đăng ký" trong tên Cục).
- Lặp từ ("thì thì"), lỗi hay gặp ("bảo đồng bộ" → "bảo đảm đồng bộ"), câu kết thiếu "./.".

---

## 4. Sửa và chạy lại

Nói với Claude bằng lời thường, ví dụ:
- "Bỏ ý 6b, gộp mục 4 và 5"
- "Rút gọn thành bản ngắn như Công văn 13487"
- "Thêm ý: đề nghị bổ sung Luật Lâm nghiệp vào căn cứ"
- "Đổi người ký thành Thứ trưởng ..."
- "Tôi vừa thêm Luật Đất đai sửa đổi vào thư mục, rà soát lại phần đất đai"

Claude sửa file `ket-qua/gop-y.json` rồi xuất lại Word. Nếu anh/chị **đã sửa tay file Word**, hãy nói trước để Claude xuất ra file mới, không ghi đè.

---

## 5. Giới hạn cần biết

- **Hiểu biết pháp luật của Claude có mốc thời gian.** Luật, nghị định ban hành sau mốc đó Claude không biết nội dung.
  Cách khắc phục duy nhất: bỏ file văn bản vào hồ sơ hoặc thư viện chung.
- Claude không quét được **mã QR**, không đọc được **bản scan** chưa nhận dạng chữ, không đọc được file **.doc** (Word cũ – hãy lưu lại thành .docx).
- Claude **không quyết định quan điểm của Bộ** về vấn đề chính sách; chỉ nêu vấn đề, phương án và câu hỏi cần xin ý kiến.
- Claude **không gửi** công văn hay email. Trình ký, phát hành là việc của chuyên viên.
- Danh sách Cục trong skill là tham khảo; tên đơn vị có thể đã thay đổi.

---

## 6. Câu hỏi thường gặp

**Thư mục hồ sơ có file không liên quan thì sao?** Skill xếp vào "Chưa xác định" và báo ra; Claude tự mở xem, không ảnh hưởng kết quả.

**Có nhiều bản dự thảo (dự thảo 1, dự thảo 2)?** Skill chọn bản dài nhất. Nên để lại chỉ bản mới nhất hoặc nói rõ bản nào.

**Đã quá hạn trả lời?** Bảng kiểm kê sẽ nói rõ; anh/chị vẫn có thể cho làm tiếp.

**Muốn góp ý cho dự thảo nội bộ của Bộ (do Cục trong Bộ soạn)?** Dùng được; nói rõ khi gọi skill để Claude đổi phần kính gửi, ký tên và văn phong cho phù hợp.

**Lỗi khi chạy?**
- `No module named ...` → chạy lệnh cài đặt ở mục 1.1.
- "Định dạng .doc chưa đọc được" → mở bằng Word, Lưu thành `.docx`.
- "trang không có lớp chữ (bản scan)" → xin bản Word hoặc dùng công cụ nhận dạng chữ (OCR).
