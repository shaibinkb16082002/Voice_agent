#!/bin/bash

echo "========================================"
echo "  Starting Voice Agent Backend Server"
echo "========================================"
echo ""

cd Backend/voice_agent

echo "Checking Python installation..."
python --version
echo ""

echo "Starting FastAPI server on http://localhost:8000..."
echo "Press Ctrl+C to stop the server"
echo ""

python api_server.py
