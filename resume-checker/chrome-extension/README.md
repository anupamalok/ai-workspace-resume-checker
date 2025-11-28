# Resume Matcher Chrome Extension

A Chrome extension that allows you to match job descriptions to candidate resumes using AI-powered RAG.

## Setup

### 1. Install the Extension

1. Open Chrome and go to `chrome://extensions/`
2. Enable "Developer mode" (toggle in top right)
3. Click "Load unpacked"
4. Select the `chrome-extension` folder

### 2. Start the Backend Server

The extension requires a local API server to be running:

```bash
cd RAG-VLLM-APP
source vllm-env/bin/activate
python server.py
```

The server will run on `http://localhost:8001`

### 3. Use the Extension

1. Click the extension icon in Chrome toolbar
2. Either:
   - Paste a job description manually, OR
   - Click "Extract from Page" to auto-extract from job posting pages
3. Click "Find Matching Resumes"
4. View ranked results with match scores and explanations

## Features

- 📋 **Auto-extract** job descriptions from web pages
- 🔍 **AI-powered matching** using semantic similarity
- 📊 **Ranked results** with match scores
- 💡 **LLM explanations** for why each resume matches
- 🎯 **Top 5 matches** displayed with relevant excerpts

## API Server

The extension connects to a FastAPI server (`server.py`) that:
- Receives job descriptions
- Matches against the resume database
- Returns ranked results

Make sure the server is running before using the extension!

