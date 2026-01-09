#!/bin/bash

echo "========================================"
echo "  Starting Voice Agent Frontend"
echo "========================================"
echo ""

cd Frontend

echo "Checking Node.js installation..."
node --version
npm --version
echo ""

echo "Starting development server on http://localhost:5173..."
echo "Press Ctrl+C to stop the server"
echo ""

npm run dev
