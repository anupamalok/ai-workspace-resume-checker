# Server Restart Instructions

## The Issue
The server was using an outdated LangChain API method. This has been fixed.

## How to Restart the Server

### Step 1: Stop the Current Server
- Find the terminal where `python server.py` is running
- Press `Ctrl+C` to stop it

### Step 2: Start the Server Again
```bash
cd RAG-VLLM-APP
source vllm-env/bin/activate
python server.py
```

### Step 3: Verify It's Working
In a new terminal:
```bash
curl http://localhost:8001/health
```

You should see: `{"status":"ok","message":"Resume Matcher API is running"}`

## What Was Fixed
- Changed `retriever.get_relevant_documents()` to `retriever.invoke()` 
- This matches the newer LangChain API

The extension should now work correctly!

