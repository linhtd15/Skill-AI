# Bộ nhận diện (thuong-hieu)

- `brand.json`: tên, dòng người/đơn vị biên soạn mặc định (`byline`), đường dẫn logo nền sáng (`logo`) và nền tối (`logo_dark`), ghi chú chân trang (`footer_note`).
- `logo/`: `logo.png` (chữ màu, dùng trên nền sáng) và `logo-toi.png` (chữ trắng, dùng trên nền tối).
- `templates/ebook/`: mẫu ebook A4 (`build.py`, `style.css`, `cover.css`, ví dụ trong `example/`).

Đổi logo mặc định: thay hai file trong `logo/` (PNG nền trong suốt). Đổi riêng cho một tài liệu: chạy `dung`/`landing` với `--logo` và `--logo-toi`.
Đặt biến môi trường `BRAND_DIR` để dùng một thư mục nhận diện khác.
