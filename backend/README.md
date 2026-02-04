# Chat Summarizer Backend

FastAPI backend for Arabic voice transcription using your fine-tuned Whisper model.

## Features

- 🎤 **Voice Transcription** - Uses `zaki982/whisper-turbo-aljazeera-lora` for Arabic speech-to-text
- 💾 **SQLite Database** - Stores conversations and messages
- 📁 **Audio File Upload** - Supports WAV, MP3, M4A, WebM, OGG, FLAC
- 🔌 **REST API** - Full CRUD for conversations and messages

## Prerequisites

- Python 3.10+
- CUDA-capable GPU (recommended for fast transcription)
- FFmpeg (for audio processing)

## Installation

### 1. Create Virtual Environment

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. Install PyTorch with CUDA (if you have GPU)

```bash
# For CUDA 11.8
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# For CUDA 12.1
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# CPU only (slower)
pip install torch torchvision torchaudio
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install FFmpeg

**Windows:**
```bash
# Using Chocolatey
choco install ffmpeg

# Or download from https://ffmpeg.org/download.html
```

**Linux:**
```bash
sudo apt install ffmpeg
```

**Mac:**
```bash
brew install ffmpeg
```

## Running the Server

```bash
# From the backend folder
python run.py
```

Or with uvicorn directly:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Conversations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/conversations/` | List all conversations |
| POST | `/api/conversations/` | Create new conversation |
| GET | `/api/conversations/{id}` | Get conversation with messages |
| PUT | `/api/conversations/{id}` | Update conversation title |
| DELETE | `/api/conversations/{id}` | Delete conversation |

### Messages

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/conversations/{id}/messages` | Get all messages |
| POST | `/api/conversations/{id}/messages` | Add message |
| DELETE | `/api/conversations/{id}/messages/{msg_id}` | Delete message |

### Transcription

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/transcribe/` | Upload audio and transcribe |
| GET | `/api/transcribe/status` | Check model status |
| POST | `/api/transcribe/load-model` | Pre-load model |

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── config.py           # Configuration settings
│   ├── database.py         # SQLite database setup
│   ├── main.py             # FastAPI application
│   ├── models.py           # SQLAlchemy models
│   ├── schemas.py          # Pydantic schemas
│   ├── routers/
│   │   ├── conversations.py  # Conversation endpoints
│   │   └── transcription.py  # Transcription endpoints
│   └── services/
│       └── whisper_service.py  # Whisper model wrapper
├── data/                   # SQLite database (auto-created)
├── uploads/                # Uploaded audio files (auto-created)
├── requirements.txt
└── run.py
```

## Environment Variables (Optional)

Create a `.env` file:

```env
# Custom database path
DATABASE_URL=sqlite:///./data/chat_summarizer.db

# Custom upload directory
UPLOAD_DIR=./uploads
```

## First Run

On first run:
1. Database tables are automatically created
2. The Whisper model is downloaded from Hugging Face (~3GB)
3. Model is loaded into GPU memory

**Tip:** Call `/api/transcribe/load-model` before first transcription to pre-warm the model.

## Testing Transcription

```bash
curl -X POST "http://localhost:8000/api/transcribe/" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@your_audio.wav"
```

## Troubleshooting

### CUDA Out of Memory
- Reduce `batch_size` in `whisper_service.py`
- Use `torch_dtype=torch.float32` for CPU fallback

### FFmpeg Not Found
- Ensure FFmpeg is in your PATH
- Restart terminal after installation

### Model Download Issues
- Check internet connection
- Verify Hugging Face access
