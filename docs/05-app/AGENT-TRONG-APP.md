# Làm cả video trong app: tab "▶ Agent"

> Hào chốt 03/12/2026: dựng video thật **bằng app trên PC**, bấm nút, duyệt 4 cổng ngay trong app. Bước cần AI hiểu nội dung (chia cảnh, chọn chữ hook/số liệu, mô tả ảnh kho, học phong cách video tham khảo, sửa theo góp ý) do **app tự gọi Claude Code trên PC** (lệnh `claude`), dùng gói Claude của Hào, không cần khoá API.

## Mở app
Bấm đúp `C:\HSL\video-studio\chay-studio.bat` → trình duyệt mở app. Cập nhật mã trước: `git -C C:\HSL pull`.

## Một video, từ đầu đến cuối
1. **Dự án mới** (nút ＋): kéo thả video thô hoặc dán link Drive. Đặt tên `<ngày>_tiktok_<dự-án>_<chủ-đề>`.
2. Mở tab **▶ Agent**, điền những ô có (ô nào không có để trống):
   - **Kịch bản**: link Google Doc (chia sẻ "Bất kỳ ai có đường liên kết") hoặc file .txt → máy tự xếp clip quay lộn xộn theo kịch bản.
   - **Tài nguyên dự án**: link thư mục Drive ảnh/video → tự trám cảnh đúng lúc nói tới (cần đã chọn thư mục kho trên PC, nút 📦 Kho).
   - **Tên ngắn dự án** trong kho, ví dụ `happy-one-elite`.
   - **Video tham khảo**: link TikTok/YouTube/Drive hoặc file → máy đo nhịp, Claude viết mẫu edit theo phong cách đó (chỉ học nhịp và cấu trúc, không chép hình/âm của người khác).
   - **Bản YouTube**: tick nếu muốn thêm bản 16:9.
3. Bấm **▶ Bắt đầu**. Máy chạy nền; tới bước cần AI thì Claude tự làm (dòng "⏳ Claude đang làm…").
4. **Cổng 1 · Lời nói**: bảng từ máy nghe chưa chắc, tên riêng, con số. Mặc định "Đúng"; từ sai chọn "Sửa thành" và gõ từ đúng; đoạn nói lặp/vấp tick "Cắt". Bấm **Gửi trả lời**.
5. **Cổng 2 · Hiệu ứng**: chọn hiệu ứng từng cảnh trong trang hiện ngay trong app → **Gửi lựa chọn** (hoặc **Làm hết theo đề xuất**).
6. **Cổng 3 · Storyboard**: ảnh lưới từng cảnh, kế hoạch dựng (hook, nhấn, zoom, âm), cảnh trám, màu trước/sau. Ổn → **Chốt phương án**. Muốn đổi → "Muốn sửa gì?", ghi bằng lời, **Gửi góp ý**: Claude sửa rồi storyboard hiện lại để duyệt.
7. **Cổng 4 · Bản xem 540×960** (có vạch vùng an toàn): xem ngay trong app → **Duyệt, dựng bản cuối**, hoặc góp ý (quay lại cổng 3).
8. **Xong**: xem video cuối (+ YouTube), chọn ảnh bìa (3 phương án mỗi khung) → ghi vào `ANH-BIA.md`.

## Khi có trục trặc
- **Máy chưa có lệnh `claude`** (kiểm: `python scripts\kiem_may.py`, dòng "Claude Code dòng lệnh"): app hiện việc cần làm; mở Anti trong `C:\HSL`, dán việc đó cho Claude, xong bấm **Chạy tiếp**. Cài lệnh: `npm install -g @anthropic-ai/claude-code`, chạy `claude` một lần để đăng nhập.
- **Claude làm xong mà agent vẫn chờ đúng việc đó**: app dừng, không lặp; xem "Nhật ký máy và Claude" ở cuối tab, nhờ Claude trong Anti sửa tay.
- **Đang chạy agent thì không bấm Lưu** (app chặn): agent đang ghi timeline; chạy xong app tự nạp bản mới.

## Bên trong (cho Claude)
- Máy chủ: `studio/agent_app.py` (chạy `scripts/agent.py` nền, tự gọi `scripts/goi_claude.py` khi mã thoát 20, dừng nếu Claude không gỡ được việc). Đường: `GET/POST /api/p/<tên>/agent`, `POST …/agent/cong1|gopy|anhbia`, `GET …/tep?f=`.
- Claude được gọi chỉ với Read/Write/Edit/Glob/Grep (không chạy lệnh, không lên mạng); việc ghi ở `projects/<tên>/build/VIEC-CLAUDE.md`, nhật ký `build/claude.log`. Kết quả vẫn qua các bước kiểm của agent (chữ/số phải khớp lời nói hoặc nguồn).
