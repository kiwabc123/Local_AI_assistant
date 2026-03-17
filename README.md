# Local AI Chat

A local AI chat application using Ollama, Python FastAPI, and React + Vite + TypeScript.

## Prerequisites

1. **Ollama** - Download from https://ollama.com
2. **Python 3.10+** - For backend
3. **Node.js 18+** - For frontend (Vite 4+ requirement)

## Setup

### 1. Install Ollama and pull a model

```bash
# After installing Ollama, pull Llama 3
ollama pull llama3
```

### 2. Setup Backend

```bash
cd backend

# Create virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 3. Setup Frontend

```bash
cd frontend
npm install
```

## Running the Application

### 1. Start Ollama (if not running)

```bash
ollama serve
```

### 2. Start Backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 3. Start Frontend

```bash
cd frontend
npm run dev
```

### 4. Open the app

Go to http://localhost:5173

## Features

- [x] Chat with local AI (Llama 3 via Ollama)
- [x] Streaming responses (SSE)
- [x] Non-streaming batch mode (toggle with ⚡/📦 buttons)
- [x] Chat history saved to localStorage
- [x] Clear chat history button
- [x] Dark theme UI
- [x] Speed test suite (unit test style)

## Roadmap

- [x] Basic chat interface
- [x] Streaming support
- [x] Speed test suite
- [ ] Model selector dropdown in UI
- [ ] Multi-turn conversation context management
- [ ] Export chat history (JSON / Markdown)
- [ ] Light theme support
- [ ] Docker Compose setup for one-command launch
- [ ] Support for image/multimodal models

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/api/models` | GET | List available Ollama models |
| `/api/chat` | POST | Chat (streaming or batch mode) |
| `/api/chat/sync` | POST | Chat without streaming |
| `/api/speedtest/quick` | GET | Quick speed test (3 tests, 1 run each) |
| `/api/speedtest` | GET | Full speed test suite (5 tests, 3 runs each) |

### Speed Test Examples

```bash
# Quick test
curl http://localhost:8000/api/speedtest/quick

# Full test suite with custom runs
curl "http://localhost:8000/api/speedtest?runs=5&model=llama3"
```

## Project Structure

```
local-ai/
├── backend/
│   ├── main.py           # FastAPI server
│   └── requirements.txt  # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.tsx       # Main chat component
│   │   ├── api.ts        # API calls
│   │   ├── types.ts      # TypeScript types
│   │   └── hooks/
│   │       └── useLocalStorage.ts
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## Performance Tips

- Use smaller models for faster responses: `llama3.2:1b`, `phi3:mini`
- Enable GPU acceleration in Ollama for 5-10x speedup
- Adjust `num_predict` (max tokens) to limit response length
- Use batch mode (📦) instead of streaming for benchmarking
