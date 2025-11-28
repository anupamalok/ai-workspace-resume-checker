# Chrome Extension Installation Guide

## Quick Start

### Step 1: Start the Backend Server

```bash
cd RAG-VLLM-APP
source vllm-env/bin/activate
python server.py
```

You should see:
```
Starting server on http://localhost:8001
API endpoint: http://localhost:8001/api/match
```

**Keep this terminal running!**

### Step 2: Install the Extension

1. Open Chrome
2. Go to `chrome://extensions/`
3. Enable **"Developer mode"** (toggle in top-right corner)
4. Click **"Load unpacked"**
5. Navigate to and select the `chrome-extension` folder:
   ```
   RAG-VLLM-APP/chrome-extension
   ```
6. The extension should now appear in your extensions list

### Step 3: Use the Extension

1. Click the extension icon in Chrome toolbar (or pin it)
2. The popup will open
3. Either:
   - **Paste** a job description manually, OR
   - Click **"📋 Extract from Page"** to auto-extract from job posting pages
4. Click **"🔍 Find Matching Resumes"**
5. View the ranked results!

## Features

✅ **Auto-extract** job descriptions from web pages  
✅ **AI-powered matching** with semantic similarity  
✅ **Ranked results** with match scores  
✅ **LLM explanations** for each match  
✅ **Top 5 matches** with relevant excerpts  

## Troubleshooting

### Extension shows "Server not running"
- Make sure `python server.py` is running
- Check that port 8001 is not blocked
- Verify the server responds: `curl http://localhost:8001/health`

### "Error: Network error"
- Check if the server is running
- Verify CORS is enabled in server.py
- Check browser console for detailed errors (F12)

### No results found
- Make sure you've built the index: `python buildIndex.py`
- Check that resumes are in the `resumes/` folder
- Verify the FAISS index exists: `ls faiss_resume_index/`

## API Endpoints

- `GET /health` - Health check
- `POST /api/match` - Match resumes to job description

Request format:
```json
{
  "job_description": "Your job description here..."
}
```

Response format:
```json
{
  "total_resumes_found": 11,
  "top_matches": [
    {
      "resume": "filename.pdf",
      "match_score": 2.456,
      "num_matching_chunks": 3,
      "explanation": "Why this matches...",
      "top_chunks": [...]
    }
  ]
}
```

