#!/bin/bash
# NeuralPulse Launcher — starts local RSS proxy + opens the app
DIR="$(cd "$(dirname "$0")" && pwd)"
PROXY_PORT=8766

# Kill any existing proxy on that port
lsof -ti:$PROXY_PORT 2>/dev/null | xargs kill -9 2>/dev/null

# Start the proxy in the background
python3 "$DIR/rss_proxy.py" $PROXY_PORT &
PROXY_PID=$!

# Wait a moment for the proxy to start
sleep 1

# Open the app
open -a Safari "$DIR/NeuralPulse.html"

# Keep the terminal open showing proxy logs
echo "NeuralPulse proxy running (PID $PROXY_PID). Close this window to stop."
wait $PROXY_PID
