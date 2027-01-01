# Đo chi phí máy chủ cho ReadEase Cloud

Bước 1 của hướng ReadEase Cloud: đo xem mỗi giờ nghe tốn bao nhiêu tiền máy chủ
và người nghe phải chờ bao lâu cho câu đầu tiên. Bộ đo chạy đúng hai giọng app
đang dùng: VieNeu-TTS v3 Turbo (tiếng Việt) và Kokoro-82M (tiếng Anh).

## Đo những gì

| Chỉ số | Ý nghĩa |
|---|---|
| Nạp (`load_s`) | Thời gian máy chủ mới bật lên mới đọc được câu đầu (khởi động lạnh) |
| RTF 1 luồng | Thời gian sinh / thời lượng audio, khi chỉ một người nghe. Dưới 1 là kịp đọc |
| Câu đầu | Từ lúc gửi câu đến lúc có tiếng đầu tiên (trung vị và p90) |
| Thông lượng | Số giây audio làm ra mỗi giây khi phục vụ nhiều người cùng lúc. GPU: gộp lô B=1…32 câu; CPU: nhiều tiến trình |
| USD/giờ nghe | Giá máy mỗi giờ ÷ thông lượng. Cột "chạy kín" là mức sàn, "bận 50%" gần với máy thuê để chạy cả ngày |

Bộ câu thử nằm trong `corpus.py`: câu sách thật, dài ngắn lẫn lộn.

## Cách 1 (nên dùng): Modal

Gói Starter của Modal có 30 USD miễn phí mỗi tháng. Máy CPU chạy được không cần thẻ,
nhưng máy GPU chỉ chạy khi tài khoản đã gắn thẻ (tiền vẫn trừ vào 30 USD miễn phí
trước; nên đặt spend limit thấp, ví dụ 5 USD). Chưa có thẻ thì chỉ đo CPU:
`BENCH_CPU_ONLY=1 uv run --with modal modal run scripts/cloud_bench/modal_bench.py --only CPU`. Cả lượt đo (T4, L4, A10, L40S và CPU 8 nhân) tốn
chừng 1–3 USD trong hạn mức đó.

1. Đăng ký tại https://modal.com bằng tài khoản GitHub.
2. Trên Mac, trong thư mục repo:
   ```bash
   uv run --with modal modal setup        # mở trình duyệt để cho phép, một lần
   uv run --with modal modal run scripts/cloud_bench/modal_bench.py
   ```
   Chỉ đo một loại máy: `... modal_bench.py --only L4`.
3. Kết quả ở `scripts/cloud_bench/results/` (`summary.md` là bảng tóm tắt).

## Cách 2: máy thuê theo giờ (RunPod, Vast.ai)

Thuê một máy Linux có GPU (ví dụ RunPod L4 hoặc Vast.ai RTX 3090), mở terminal của máy đó:

```bash
git clone https://github.com/wblekhoa/readease && cd readease/scripts/cloud_bench
PRICE=0.69 LABEL="RunPod L4" bash run_on_pod.sh
```

`PRICE` là giá mỗi giờ nhà cung cấp hiển thị. Đo xong nhớ **tắt máy** (Stop/Terminate),
vì máy thuê theo giờ tính tiền cả khi ngồi không.

## Gộp kết quả

```bash
python scripts/cloud_bench/summarize.py scripts/cloud_bench/results/*.json
```
