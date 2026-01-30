#!/bin/bash
# RealitySync Debugger - Quick Start Script (Linux/Mac)
# Usage: ./run_debug.sh [URL] [DURATION]

URL=${1:-http://localhost:5173}
DURATION=${2:-300}

echo ""
echo "========================================"
echo "  RealitySync Debugger - Quick Start"
echo "========================================"
echo ""
echo "Target URL: $URL"
echo "Max Duration: $DURATION seconds"
echo ""
echo "Press ESC in the browser to stop recording."
echo ""

# Change to script directory
cd "$(dirname "$0")"

# Run the debugger
python -m realitysync capture "$URL" --duration "$DURATION"

echo ""
echo "Done! Check the .debug_sessions folder for results."
