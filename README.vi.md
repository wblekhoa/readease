<p align="center"><img src="assets/readme/cover.vi.png" width="100%" alt="ReadEase: Nghe sách và tài liệu ngay trên máy Mac. Trình đọc với đoạn đang đọc được tô sáng"></p>

# ReadEase — Thư Âm

[English](README.md) · **Tiếng Việt** · [Hướng dẫn cài](INSTALL.md) · [Trang giới thiệu](https://wblekhoa.github.io/readease/)

**Miễn phí, mã nguồn công khai, dùng phi thương mại** ([PolyForm Noncommercial 1.0.0](LICENSE)).

ReadEase đọc thành tiếng sách và tài liệu ngay trên máy Mac: EPUB, PDF, Word, Markdown và nhiều loại khác, hoặc bất kỳ đoạn chữ nào bạn dán hay bôi đen. Giọng đọc tiếng Việt và tiếng Anh **chạy trên máy bạn**. Bạn không cần API key, không cần tài khoản, và đọc được khi không có mạng sau khi tải giọng.

<p align="center">
  <img src="assets/readme/vi-library.png" width="400" alt="Thư viện: bìa sách và tiến độ đã đọc">
  <img src="assets/readme/vi-highlight.png" width="400" alt="Trình đọc: một câu được chọn, năm màu tô và nút ghi chú">
</p>
<p align="center">
  <img src="assets/readme/vi-translate.png" width="400" alt="Dịch trước khi đọc: cài đặt dịch ngay trên máy">
  <img src="assets/readme/vi-voices.png" width="400" alt="Giọng đọc và mô hình: máy đọc được gì, kèm nút tải">
</p>
<p align="center"><sub>Thư viện · Tô màu và ghi chú · Dịch trước khi đọc · Giọng đọc. Nội dung minh hoạ.</sub></p>

## Tải và cài

### [Tải ReadEase 0.1.30 cho Mac Apple Silicon - 131 MB](https://github.com/wblekhoa/readease/releases/download/v0.1.30/ReadEase-0.1.30-arm64.dmg)

Mở file `.dmg` rồi kéo **ReadEase** vào thư mục **Applications**. App đã được ký và Apple công chứng, nên mở như mọi app khác. Có cả bản [.zip](https://github.com/wblekhoa/readease/releases/download/v0.1.30/ReadEase-0.1.30-arm64.zip) (122 MB). Khi có bản mới, app sẽ báo. Các bản khác: [trang Releases](https://github.com/wblekhoa/readease/releases).

### Chọn giọng đọc

Màn đầu tiên, **Chọn cách đọc để bắt đầu**, liệt kê các giọng. App chỉ tải đúng giọng bạn chọn, và bạn thêm hay xoá được sau ở **Giọng đọc & mô hình**.

| Bạn muốn đọc | Giọng | Tải về |
| --- | --- | --- |
| Tiếng Việt | VieNeu *Tiêu chuẩn*, 20 giọng | 330 MB |
| Tiếng Việt, chất lượng cao nhất | VieNeu *Cao nhất*, đọc chậm hơn khoảng 11 % | 625 MB |
| Tiếng Việt, giọng kể chuyện | VoxCPM2, 14 giọng. Cần máy 16 GB bộ nhớ; câu đầu tiên có thể mất đến một phút | 3,3 GB |
| Tiếng Anh | Kokoro, 6 giọng Mỹ | 330 MB |
| Cả hai, bằng giọng trả phí | ElevenLabs, bằng khoá API của bạn | không cần |

### Máy cần gì

| Yêu cầu | Chi tiết |
| --- | --- |
| Máy Mac | Apple Silicon (M1 trở lên). Không hỗ trợ máy Intel |
| macOS | macOS 15 trở lên |
| Bộ nhớ | 8 GB chạy được; 16 GB mượt hơn khi dùng cả hai thứ tiếng |
| Dung lượng | Khoảng 290 MB cho app, cộng giọng bạn chọn |
| Mạng | Để tải app, tải giọng và kiểm tra bản mới |

Cấp quyền và xử lý lỗi: [INSTALL.md](INSTALL.md).

## Làm được gì

- **Thư viện.** Mở EPUB, PDF, Word, RTF, ODT, Markdown, HTML, TXT, hoặc lấy sách từ Apple Books. App nhớ chỗ bạn đang đọc.
- **Đọc từ đoạn bất kỳ.** Bấm ▶ cạnh một đoạn, ReadEase đọc tiếp từ đó và sang cả chương sau. Hoặc bôi đen một phần để chỉ nghe phần đó.
- **Tô màu và ghi chú.** Năm màu, ghi chú ở bất kỳ đoạn nào, sao chép tất cả ra Markdown.
- **Đọc sách bằng bản dịch.** ReadEase dịch từng chương, đặt bản dịch dưới mỗi đoạn. Bộ dịch chạy ngay trên máy.
- **Quét đọc ở mọi app.** Bôi đen chữ trong trình duyệt, PDF hay email rồi nhấn **Option-Command-R**. Nhấn lại để dừng.
- **Dán nội dung.** Tối đa 100.000 ký tự. Lưu được thành file WAV kèm phụ đề.
- **Xuất sách nói.** Lưu vài chương hoặc cả sách thành file M4B có mốc chương và bìa.
- **Ngắt nghỉ tự nhiên.** Tiêu đề, danh sách và chương có nhịp riêng. Trích dẫn và chú thích dài được bỏ qua hoặc rút gọn, tuỳ bạn chọn.
- **Cách đọc riêng.** Dạy app đọc đúng một cái tên hay chữ viết tắt.
- **Hình trong EPUB.** Hình hiện đúng thứ tự, giọng đọc nhắc bạn khi nào nên nhìn.
- **Lịch sử.** Nghe lại nội dung đã dán hoặc quét. Mặc định giữ 30 ngày, tắt được.
- **Giao diện tiếng Việt và tiếng Anh.**

## Cách dùng

**Đọc sách.** Mở **Thư viện**, chọn **Mở sách hoặc tài liệu** hoặc kéo tệp vào, rồi bấm ▶ cạnh một đoạn. Giọng và tốc độ nằm ở thanh phía dưới.

**Quét đọc ở app khác.** Lần đầu, cho phép ReadEase trong **Cài đặt hệ thống > Quyền riêng tư & Bảo mật > Trợ năng**. ReadEase sao chép phần bạn bôi đen rồi trả lại clipboard như cũ. App chỉ đọc khi bạn nhấn phím tắt, và từ chối nội dung được trình quản lý mật khẩu đánh dấu bí mật.

**Chuyển ghi chú giữa hai bản sách.** Mục **Chuyển ghi chú** chép highlight và ghi chú trong Apple Books sang bản khác của cùng cuốn sách. Bạn xem trước rồi mới chép. App chỉ thêm ghi chú, và chỉ ở những chương giống hệt nhau. Hãy thoát Apple Books trước khi chép. Bản sao lưu nằm ở `~/Library/Application Support/VieNeu Reader/AppleBooksBackups/`. Nếu bạn bật iCloud cho Apple Books, các ghi chú này cũng hiện trên thiết bị khác.

## Quyền riêng tư

- Với giọng trên máy, **tài liệu của bạn không rời khỏi máy**. Không tài khoản, không quảng cáo, không theo dõi.
- Giọng trả phí ElevenLabs chỉ hoạt động khi bạn tự thêm khoá. Khi đó đoạn đang đọc được gửi thẳng tới ElevenLabs. Giá hiện trước khi bạn bấm đọc, và bạn đặt được mức chi tối đa.
- Tài liệu, tiến độ, ghi chú và giọng đọc nằm ở `~/Library/Application Support/VieNeu Reader/`. Cập nhật app không làm mất chúng.

Chi tiết: [PRIVACY.md](PRIVACY.md).

## Giới hạn hiện tại

- PDF scan cần OCR trước. PDF có mật khẩu và EPUB có DRM không mở được.
- Trình đọc EPUB chưa dựng lại bố cục cố định, bảng phức tạp hay hình tương tác.
- Giọng trên máy chỉ đọc tiếng Việt và tiếng Anh.

## Chạy local để phát triển

Ngoài các yêu cầu hệ thống ở trên, contributor nên dùng `uv` và Python 3.13 được khóa bởi dự án:

```bash
git clone https://github.com/wblekhoa/readease.git
cd readease
uv sync --locked --managed-python --python 3.13
./scripts/verify.sh
```

`uv.lock` là nguồn sự thật cho dependency. Đừng thêm model weights, tài liệu có bản quyền, audio sinh ra, database, cache hoặc dữ liệu người dùng vào repository. Xem [CONTRIBUTING.md](CONTRIBUTING.md) để biết quy ước đóng góp.

## Khi gặp lỗi

1. Nếu lỗi khi chuẩn bị giọng, kiểm tra mạng rồi bấm **Thử lại**.
2. Nếu đang nhập tài liệu thì bị ngắt, mở lại đúng tệp đó. ReadEase không bao giờ xoá tệp gốc.
3. Vẫn không được? Mở [một issue](https://github.com/wblekhoa/readease/issues). Nếu app bị crash, giữ báo cáo mới nhất trong `~/Library/Logs/DiagnosticReports/`.

## Giấy phép

Phần mã nguồn, tài liệu và khung ứng dụng first-party được chia sẻ theo [PolyForm Noncommercial 1.0.0](LICENSE): được dùng, sửa và chia sẻ cho mục đích phi thương mại theo điều khoản giấy phép; không được thương mại hóa ReadEase, bản sửa đổi hoặc sản phẩm dựa trên khung này nếu chưa có giấy phép riêng bằng văn bản từ chủ sở hữu bản quyền áp dụng. Đây là source-available, không phải giấy phép open-source theo định nghĩa OSI.

Model VieNeu, codec MOSS và các dependency giữ giấy phép riêng của nhà cung cấp. Xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), thư mục [`legal/`](legal/) và [PRIVACY.md](PRIVACY.md). Mỗi bản source/app mang provenance ID tĩnh `READEASE-THU-AM-NC-2026-01`; marker này không chứa thông tin người dùng, không kết nối mạng và không theo dõi.
