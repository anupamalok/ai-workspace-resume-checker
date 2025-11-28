#!/bin/bash

# Resume Matcher - Installation Script
# This script sets up the Resume Matcher application

set -e  # Exit on error

echo "=========================================="
echo "Resume Matcher - Installation Script"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Error: Python 3.10 or higher is required. Found: Python $PYTHON_VERSION"
    echo "Please install Python 3.10+ and try again."
    exit 1
fi

echo "✓ Python version: $PYTHON_VERSION"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ -d "vllm-env" ]; then
    echo "Virtual environment already exists. Skipping..."
else
    python3 -m venv vllm-env
    echo "✓ Virtual environment created"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source vllm-env/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip
echo "✓ pip upgraded"
echo ""

# Install dependencies
echo "Installing dependencies..."
echo "This may take several minutes..."
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Check if resumes folder exists
if [ ! -d "resumes" ]; then
    echo "Creating resumes folder..."
    mkdir -p resumes
    echo "✓ Resumes folder created"
    echo "Note: Add your resume PDFs to the 'resumes' folder"
    echo ""
fi

# Check if FAISS index exists
if [ ! -d "faiss_resume_index" ]; then
    echo "⚠ FAISS index not found. You'll need to build it after adding resumes."
    echo "Run: python buildIndex.py"
    echo ""
else
    echo "✓ FAISS index found"
    echo ""
fi

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
# Server Configuration
SERVER_HOST=0.0.0.0
SERVER_PORT=8001

# Model Configuration
EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
LLM_MODEL=Qwen/Qwen2.5-1.5B-Instruct
EOF
    echo "✓ .env file created"
    echo ""
fi

echo "=========================================="
echo "Installation Complete! 🎉"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Add resume PDFs to the 'resumes' folder"
echo "2. Build the index: python buildIndex.py"
echo "3. Start the server: python server.py"
echo "4. Install the Chrome extension from chrome-extension/"
echo ""
echo "For detailed instructions, see INSTALL.md"
echo ""

