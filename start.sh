#!/bin/bash
echo "=========================================="
echo "  Lakshmi Chits - Stock Intelligence"
echo "  Starting server..."
echo "=========================================="
echo ""

cd "$(dirname "$0")"

# Check if requirements are installed
python3 -c "import fastapi" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing Python dependencies..."
    pip3 install -r requirements.txt
fi

echo ""
echo "Starting Lakshmi Chits on http://localhost:8000"
echo "Press Ctrl+C to stop."
echo ""

python3 -m backend.main
