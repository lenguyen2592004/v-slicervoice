# V-SlicerVoice

MVP **Web-based Conversational Medical Viewer** — điều khiển ảnh y khoa bằng giọng nói tiếng Việt thông qua WebSocket.

## Kiến trúc tổng quan

```text
v-slicervoice/
├── backend/          # FastAPI + faster-whisper + llama-cpp-python
│   ├── main.py       # WebSocket endpoint & health check
│   ├── asr_engine.py # Speech-to-text
│   ├── nlu_engine.py # Text-to-command (LLM + fallback)
│   ├── config.py     # Tập trung cấu hình
│   ├── models/       # Chứa checkpoint Whisper & Gemma GGUF
│   ├── requirements.txt
│   └── Dockerfile
└── frontend/         # HTML/JS mock viewer
    ├── index.html
    └── app.js
```

## Yêu cầu

- Python 3.10+
- `ffmpeg` (đã được cài trong Dockerfile; local cần tự cài nếu chạy trực tiếp)
- Microphone cho trình duyệt

## Chuẩn bị model

### 1. Whisper

`faster-whisper` sẽ tự động tải model `"tiny"` về cache khi chạy lần đầu.  
Nếu muốn dùng checkpoint CTranslate2 đã convert, đặt vào:

```text
backend/models/whisper-tiny-ct2/
```

và đặt biến môi trường:

```bash
export WHISPER_MODEL_PATH=backend/models/whisper-tiny-ct2
```

### 2. Gemma-2B-IT GGUF

Tải model từ Hugging Face (ví dụ: `google/gemma-2b-it` được lượng tử hóa bởi community) và đặt vào:

```text
backend/models/gemma-2b-it-q4.gguf
```

Hoặc chạy helper script (sửa URL trong file trước khi chạy):

```bash
cd backend
python download_models.py
```

Nếu chưa có model Gemma, backend vẫn khởi động được và sử dụng rule-based fallback để parse lệnh.

## Chạy local

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

Backend sẽ chạy tại: http://localhost:8080  
Health check: http://localhost:8080/  
WebSocket: `ws://localhost:8080/ws`

Hoặc chạy nhanh bằng Docker Compose (yêu cầu Docker):

```bash
cp backend/.env.example backend/.env  # tùy chỉnh nếu cần
docker-compose up --build
```

### Frontend

Mở file `frontend/index.html` trực tiếp trong trình duyệt, hoặc phục vụ bằng một static server:

```bash
cd frontend
python -m http.server 3000
```

Truy cập: http://localhost:3000

> Lưu ý: Vì giao diện kết nối đến `ws://localhost:8080/ws`, hãy đảm bảo backend đã chạy trước.

## Sử dụng

1. Bấm giữ nút **"Nhấn giữ để nói"**.
2. Nói lệnh tiếng Việt, ví dụ:
   - *"Phóng to 1.5 lần"*
   - *"Thu nhỏ một nửa"*
   - *"Chuyển đến lát cắt 50"*
3. Thả nút để gửi audio lên server.
4. Xem kết quả transcript và hành động trong panel trạng thái.

## Triển khai lên Google Cloud Run

Thay `[PROJECT-ID]` bằng ID project GCP của bạn:

```bash
# 1. Build & push image
gcloud builds submit --tag gcr.io/[PROJECT-ID]/v-slicervoice-backend:latest ./backend

# 2. Deploy service
gcloud run deploy v-slicervoice-backend \
    --image gcr.io/[PROJECT-ID]/v-slicervoice-backend:latest \
    --platform managed \
    --region asia-east1 \
    --memory 2Gi \
    --cpu 2 \
    --allow-unauthenticated
```

Sau khi deploy, cập nhật `WS_URL` trong `frontend/app.js` thành URL Cloud Run (dạng `wss://...`).

## Biến môi trường

| Biến | Mặc định | Mô tả |
|------|----------|-------|
| `PORT` | `8080` | Cổng lắng nghe |
| `WHISPER_MODEL_PATH` | `backend/models/whisper-tiny-ct2` | Đường dẫn checkpoint Whisper |
| `WHISPER_DEVICE` | `cpu` | Thiết bị chạy Whisper |
| `WHISPER_COMPUTE_TYPE` | `int8` | Kiểu tính toán Whisper |
| `LLM_MODEL_PATH` | `backend/models/gemma-2b-it-q4.gguf` | Đường dẫn model Gemma |
| `LLM_N_THREADS` | `2` | Số luồng CPU cho LLM |
| `LLM_TEMPERATURE` | `0.1` | Nhiệt độ sinh văn bản |

## Cải tiến so với bản đặc tả gốc

- **Tách cấu hình** ra `config.py`, dễ chỉnh qua biến môi trường.
- **Graceful degradation**: nếu thiếu model Gemma hoặc Whisper local, backend vẫn chạy bằng fallback.
- **Auto-reconnect WebSocket** ở frontend.
- **Hỗ trợ touch** cho mobile.
- **Logging** đầy đủ ở backend.
- **Error handling** cho ASR/NLU/WebSocket.
- **Manual controls** để test mà không cần microphone.

## License

Xem file `LICENSE`.
