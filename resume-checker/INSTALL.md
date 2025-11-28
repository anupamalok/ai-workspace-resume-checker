# Resume Matcher - Installation Guide

Complete installation guide for the Resume Matcher application.

## Prerequisites

- **Python 3.10 or higher** (Python 3.12 recommended)
- **pip** (Python package manager)
- **Chrome Browser** (for the extension)
- **8GB+ RAM** (recommended for running the LLM)
- **5GB+ free disk space** (for models and dependencies)

## Quick Installation

### macOS / Linux

```bash
# Make the install script executable
chmod +x install.sh

# Run the installation script
./install.sh
```

### Windows

```batch
# Double-click install.bat or run from command prompt
install.bat
```

### Manual Installation

If you prefer to install manually:

1. **Create a virtual environment:**
   ```bash
   python3 -m venv vllm-env
   ```

2. **Activate the virtual environment:**
   - macOS/Linux: `source vllm-env/bin/activate`
   - Windows: `vllm-env\Scripts\activate`

3. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

## Setup Steps

### 1. Add Resume Files

Place your resume PDFs in the `resumes/` folder:

```bash
# Create resumes folder if it doesn't exist
mkdir -p resumes

# Copy your resume PDFs to the folder
cp /path/to/your/resumes/*.pdf resumes/
```

Supported formats: **PDF**, **DOCX**, **TXT**

### 2. Build the FAISS Index

After adding resumes, build the search index:

```bash
python buildIndex.py
```

This will:
- Extract text from all resumes
- Create embeddings using sentence transformers
- Build a FAISS vector index for fast similarity search
- Save the index to `faiss_resume_index/`

**Note:** This may take a few minutes depending on the number of resumes.

### 3. Start the Server

Start the FastAPI server:

```bash
python server.py
```

The server will start on `http://localhost:8001`

You should see:
```
==============================================================
Resume Matcher API Server
==============================================================

Starting server on http://localhost:8001
API endpoint: http://localhost:8001/api/match

Press Ctrl+C to stop
==============================================================
```

**Note:** On first run, the LLM model will be downloaded (2-3 minutes). Subsequent runs will be faster.

### 4. Install Chrome Extension

1. Open Chrome and go to `chrome://extensions/`
2. Enable **Developer mode** (toggle in top-right)
3. Click **Load unpacked**
4. Select the `chrome-extension/` folder from this project
5. The extension icon should appear in your toolbar

## Verification

### Test the Server

```bash
# Health check
curl http://localhost:8001/health

# Expected response:
# {"status":"ok","message":"Resume Matcher API is running"}
```

### Test the Extension

1. Click the extension icon in Chrome
2. You should see the Resume Matcher popup
3. The status should show "✓ Connected to server"

## Troubleshooting

### Python Version Issues

**Error:** `Python 3.10 or higher is required`

**Solution:** Install Python 3.10+ from [python.org](https://www.python.org/downloads/)

### Virtual Environment Issues

**Error:** `venv: command not found`

**Solution:** Install venv module:
```bash
# macOS/Linux
sudo apt-get install python3-venv  # Ubuntu/Debian
brew install python3  # macOS

# Windows
# Python 3.10+ includes venv by default
```

### Dependency Installation Issues

**Error:** `Failed to build wheel`

**Solution:** Install build tools:
```bash
# macOS
xcode-select --install

# Ubuntu/Debian
sudo apt-get install build-essential python3-dev

# Windows
# Install Visual Studio Build Tools
```

### Model Download Issues

**Error:** `Connection timeout` or `Model not found`

**Solution:**
- Check your internet connection
- The model will be downloaded from Hugging Face on first use
- Large models (1.5GB+) may take time to download

### Port Already in Use

**Error:** `Address already in use`

**Solution:**
```bash
# Find and kill the process using port 8001
# macOS/Linux
lsof -ti:8001 | xargs kill

# Windows
netstat -ano | findstr :8001
taskkill /PID <PID> /F
```

### FAISS Index Not Found

**Error:** `FAISS index not found`

**Solution:**
```bash
# Build the index
python buildIndex.py
```

### Extension Not Connecting

**Error:** `Cannot connect to server`

**Solution:**
1. Verify the server is running: `curl http://localhost:8001/health`
2. Check Chrome extension permissions in `chrome://extensions/`
3. Ensure `host_permissions` in `manifest.json` includes `http://localhost:8001/*`

## Project Structure

```
RAG-VLLM-APP/
├── resumes/              # Place your resume PDFs here
├── faiss_resume_index/   # Generated search index
├── chrome-extension/      # Chrome extension files
├── buildIndex.py         # Script to build the index
├── server.py             # FastAPI server
├── matchResumes.py       # Core matching logic
├── ingest.py             # Document processing
├── pdf_generator.py      # PDF generation
├── requirements.txt      # Python dependencies
├── install.sh           # Installation script (macOS/Linux)
└── install.bat          # Installation script (Windows)
```

## Configuration

### Server Configuration

Edit `server.py` to change:
- Port (default: 8001)
- Host (default: 0.0.0.0)

### Model Configuration

Edit `matchResumes.py` to change:
- Embedding model (default: `sentence-transformers/all-mpnet-base-v2`)
- LLM model (default: `Qwen/Qwen2.5-1.5B-Instruct`)

### Extension Configuration

Edit `chrome-extension/popup.js` to change:
- API URL (default: `http://localhost:8001`)

## Usage

### Finding Matching Resumes

1. Open the Chrome extension
2. Enter or extract a job description
3. Click "Find Matching Resumes"
4. View ranked results with match scores

### Checking Your Resume

1. Open the Chrome extension
2. Switch to "Check My Resume" tab
3. Enter job description
4. Upload your resume
5. Click "Check Match Score"
6. View suggestions and generate improved resume

## Updating

To update the application:

```bash
# Activate virtual environment
source vllm-env/bin/activate  # macOS/Linux
# or
vllm-env\Scripts\activate  # Windows

# Update dependencies
pip install --upgrade -r requirements.txt

# Rebuild index if needed
python buildIndex.py
```

## Uninstallation

To remove the application:

```bash
# Deactivate virtual environment
deactivate

# Remove virtual environment
rm -rf vllm-env  # macOS/Linux
rmdir /s vllm-env  # Windows

# Remove Chrome extension
# Go to chrome://extensions/ and click Remove
```

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review error messages in the server console
3. Check Chrome extension console (F12 → Console tab)

## License

See LICENSE file for details.

