# Arabic Speech Recognition & Summarization Pipeline

<p align="center">
  <strong>An End-to-End Pipeline for Arabic Speech Recognition and Abstractive Summarization</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/React-18+-61DAFB.svg" alt="React">
  <img src="https://img.shields.io/badge/FastAPI-0.100+-009688.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
</p>

## 📋 Overview

This project presents a comprehensive solution for **Automatic Speech Recognition (ASR)** and **Abstractive Summarization** of Arabic content, specifically targeting broadcast news and academic lecture domains. The system addresses key challenges in Arabic NLP including linguistic diglossia, complex morphology, and resource scarcity.

### 🎯 Key Achievements

| Component | Model | Performance |
|-----------|-------|-------------|
| **ASR** | Fine-tuned Whisper Large V3 Turbo | **0.9265** LaBSE Semantic Similarity |
| **Summarization** | Fine-tuned Qwen2.5-7B-Instruct | Outperforms AraBART in ROUGE-2 & BERTScore |

## ✨ Features

### Speech Recognition
- 🎤 **Voice Recording** - Record audio directly in browser
- 📁 **Multi-format Support** - WAV, MP3, M4A, WebM, OGG, FLAC
- 🤖 **Domain-Adapted ASR** - Fine-tuned Whisper model for Arabic broadcast news (MSA)
- 🛡️ **Hallucination Filter** - Custom timestamp logic and regex cleaning for stable long-form transcription

### Text Summarization
- 📝 **Multiple Summary Modes**:
  - **Detailed** - Comprehensive summaries preserving key information
  - **Short** - Concise 2-3 sentence summaries
  - **Bullet Points** - Structured key points extraction
- 🔄 **Hierarchical Chunking** - Section-aware processing for long documents
- 💬 **Chat Interface** - Interactive Q&A about transcribed content

### Application
- 💻 **Modern Web UI** - React + TypeScript with Tailwind CSS
- 💾 **Persistent Storage** - SQLite database for conversations
- 🌐 **REST API** - Full CRUD operations with Swagger documentation

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Audio Input   │────▶│   Whisper ASR   │────▶│   Arabic Text   │
│  (Voice/Upload) │     │  (Fine-tuned)   │     │  (Transcribed)  │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Summary      │◀────│   Qwen2.5-7B    │◀────│   Hierarchical  │
│    Output       │     │  (Fine-tuned)   │     │    Chunking     │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## 🛠️ Tech Stack

### Frontend
- **React 18** + TypeScript
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **shadcn/ui** - UI components
- **TanStack Query** - Data fetching

### Backend
- **Python 3.10+** with FastAPI
- **SQLite** + SQLAlchemy - Database
- **Whisper Large V3 Turbo** - ASR (fine-tuned with QLoRA)
- **Qwen2.5-7B-Instruct** - Summarization (fine-tuned with QLoRA)
- **PyTorch** + Transformers + PEFT

## 🚀 Getting Started

### Prerequisites
- Node.js 18+
- Python 3.10+
- CUDA-capable GPU (6GB+ VRAM recommended)
- FFmpeg (for audio processing)

### Frontend Setup

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Install PyTorch with CUDA (adjust for your CUDA version)
# For CUDA 11.8
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
# For CUDA 12.1
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# Install dependencies
pip install -r requirements.txt

# Start server
python run.py
```

The API will be available at `http://localhost:8000`

### Install FFmpeg

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (using Chocolatey)
choco install ffmpeg
```

## 📖 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Main Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/transcribe/` | Transcribe audio file |
| POST | `/api/summarize/` | Summarize Arabic text |
| GET | `/api/conversations/` | List all conversations |
| POST | `/api/conversations/` | Create new conversation |
| GET | `/api/conversations/{id}` | Get conversation with messages |

## 📊 Models

### ASR Model
- **Base**: `openai/whisper-large-v3-turbo`
- **Fine-tuned**: `zaki982/whisper-turbo-aljazeera-lora`
- **Training Data**: Al Jazeera broadcast news corpus
- **Technique**: QLoRA (4-bit quantization + LoRA adapters)

### Summarization Model
- **Base**: `Qwen/Qwen2.5-7B-Instruct`
- **Adapter**: Local LoRA adapter (`qwen7b_hierarchical_summarizer/`)
- **Training Data**: Broadcast transcripts + synthetic academic lectures
- **Technique**: QLoRA with hierarchical chunking strategy

## 🧪 Evaluation Results

### ASR Performance
| Metric | Score |
|--------|-------|
| LaBSE Semantic Similarity | 0.9265 |

### Summarization Performance (vs AraBART baseline)
| Mode | ROUGE-2 | BERTScore |
|------|---------|-----------|
| Detailed | ✅ Higher | ✅ Higher |
| Bullet Points | ✅ Higher | ✅ Higher |
| Short | Comparable | ✅ Higher |

## 👥 Team

**Prepared by:**
- Mazouz Ahmed Thabet
- Djebari Besmala
- Djerbal Karim
- Mokhtari Zakaria
- Miloudi Akram
- Zergaoui Mohamed-Elamine-Ali

**Supervised by:** Prof. Guessoum Ahmed

**Institution:** The National Higher School of Artificial Intelligence (ENSIA)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for the Whisper architecture
- Alibaba Cloud for the Qwen model family
- Hugging Face for the Transformers library
- The Al Jazeera corpus contributors
