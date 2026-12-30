# Hanzi Radicals Pipeline

Web app (Flask) để sản xuất hàng loạt video dạy chữ Hán qua bộ thủ: 60 giây,
5 chữ mỗi video, khung dọc 9:16. AI (Claude) chỉ sinh nội dung (Hán Việt, mẹo
nhớ, lời thoại); hình chữ và animation được dựng bằng code từ dữ liệu bộ thủ
chuẩn nên luôn đúng.

## Cài đặt

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`ffmpeg` cần có sẵn trên máy (MoviePy dùng để encode video):

```bash
brew install ffmpeg
```

### API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

Hoặc nhập trực tiếp vào ô "Anthropic API key" trên web form (không lưu lại,
chỉ dùng cho request đó).

## Chạy web app

```bash
python app.py
```

Mở http://localhost:5050

1. Nhập 5 chữ Hán (phải có trong `data/hanzi_sample.json`) → **Sinh tập mới**.
   Claude sẽ trả về Hán Việt, mẹo nhớ, lời thoại theo đúng bộ thủ đã cho trong
   dataset (không tự đoán cách ghép).
2. Vào trang tập → **Validate** để đối chiếu JSON với dataset bộ thủ.
3. **Render video** → dùng edge-tts (giọng đọc vi-VN, miễn phí) + Pillow/MoviePy
   để dựng video mp4, lưu tại `episodes/<video_id>/video.mp4`.

## Mở rộng dataset bộ thủ

`data/hanzi_sample.json` chỉ có 5 chữ demo. Để sản xuất hàng loạt, thay file
này bằng dữ liệu đầy đủ từ
[Make Me a Hanzi](https://github.com/skishore/makemeahanzi)
(`dictionary.txt`), convert về định dạng:

```json
{ "好": { "components": ["女", "子"], "pinyin": "hǎo" } }
```

Script convert đơn giản có thể viết thêm trong `pipeline/` khi cần — repo này
chỉ cài sẵn 5 chữ để chạy demo ngay.

## Font chữ Hán

`pipeline/render.py` cần font hỗ trợ chữ Hán + tiếng Việt trong `fonts/`:
- `NotoSansSC-Bold.ttf` — chữ Hán
- `NotoSans-Regular.ttf` — chữ Latin/pinyin/tiếng Việt

Tải từ [Google Fonts](https://fonts.google.com/noto) và đặt vào `fonts/` (không
commit font vào git, mỗi máy tự tải). Nếu thiếu font, Pillow sẽ dùng font mặc
định xấu hơn nhưng vẫn chạy được.

## Cấu trúc

```
app.py                 Flask web app
pipeline/generate.py   Gọi Claude API sinh JSON nội dung
pipeline/validate.py   Đối chiếu JSON với dataset bộ thủ
pipeline/tts.py        Giọng đọc (edge-tts, free)
pipeline/render.py     Dựng video (Pillow + MoviePy)
data/hanzi_sample.json Dataset bộ thủ mẫu (5 chữ)
episodes/              Output JSON + video (không commit, gitignored)
```

## Việc chưa làm (đã biết trước)

- Chưa tích hợp dataset Make Me a Hanzi đầy đủ (chỉ có 5 chữ mẫu).
- Chưa có bước đăng bài tự động lên YouTube/TikTok/Facebook.
- Chưa phân biệt animation cho chữ "hình thanh" (bộ âm) khác với "hội ý".
- Render hiện tại là layout tĩnh theo khung, chưa có animation trượt/pop mượt
  như mô tả — là bản MVP để chạy được pipeline end-to-end trước.
