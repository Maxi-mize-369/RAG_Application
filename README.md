# PDF Chat RAG Application

A web application that allows users to upload PDF documents and ask questions about their content using Retrieval-Augmented Generation (RAG) with Groq's LLM.

## Features

- Upload PDF documents (max 16MB)
- Interactive chat interface for querying document content
- Markdown rendering for AI responses
- Dark theme UI
- Real-time processing with loading indicators

## Prerequisites

- Python 3.8 or higher
- Groq API key (free from https://console.groq.com/)
- Git

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/pdf-chat-rag.git
cd pdf-chat-rag
```

### 2. Create virtual environment
```bash
python -m venv venv
# On Windows: venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
MODEL_NAME=openai/gpt-oss-120b
TEMPERATURE=0.7
MAX_TOKENS=1024
```

## Running the Application

### Development mode
```bash
python app.py
```
The application will be available at http://localhost:5000

### Production mode (with Gunicorn)
```bash
pip install gunicorn
gunicorn --workers 2 --threads 4 --bind 0.0.0.0:5000 app:app
```

## Project Structure

```
pdf-chat-rag/
├── api/                 # Vercel serverless functions
│   ├── upload.py
│   ├── chat.py
│   └── health.py
├── public/              # Static files
│   ├── index.html
│   ├── styles.css
│   └── script.js
├── requirements.txt
└── vercel.json
```

## API Endpoints

- `GET /` - Main application page
- `GET /health` - Health check endpoint
- `POST /upload` - Upload and process PDF file
- `POST /chat` - Send chat message and get response
- `POST /reset` - Reset conversation history
- `GET /history` - Get conversation history

## Technology Stack

### Backend
- Flask - Web framework
- LangChain - RAG framework
- Groq API - LLM provider
- FAISS - Vector database
- PyPDF - PDF processing

### Frontend
- HTML5, CSS3, JavaScript
- Marked.js - Markdown rendering
- DOMPurify - HTML sanitization

## Configuration

The application can be configured via environment variables:

- `GROQ_API_KEY`: Your Groq API key (required)
- `MODEL_NAME`: Groq model to use (default: openai/gpt-oss-120b)
- `TEMPERATURE`: LLM temperature (default: 0.7)
- `MAX_TOKENS`: Maximum response tokens (default: 1024)

## Limitations

- Maximum PDF file size: 16MB
- Uploaded files are stored temporarily (not persistent across server restarts)
- Uses FakeEmbeddings for demo purposes (not production-ready)
- Chat history is in-memory only

## Deployment

### Vercel
```bash
npm i -g vercel
vercel
```


## Acknowledgments

- Built with Flask and LangChain
- Uses Groq's LLM API
- Inspired by document Q&A applications
