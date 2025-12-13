#!/bin/bash
# receive-audio.sh - Receive AUNetSend audio stream on local Mac

PORT=52800

echo "🎵 Starting audio receiver on port $PORT..."
echo "Press Ctrl+C to stop"
echo ""

# Create named pipe for audio data
FIFO="/tmp/audio_stream_$$"
mkfifo "$FIFO"

# Cleanup on exit
trap "rm -f $FIFO" EXIT

# Receive UDP audio and play it
# AUNetSend typically sends raw PCM audio data
nc -u -l "$PORT" > "$FIFO" &
NC_PID=$!

# Play the audio stream
# AUNetSend default is typically 44100Hz, 16-bit, stereo
afplay "$FIFO" &
PLAY_PID=$!

echo "✅ Audio receiver running (nc: $NC_PID, afplay: $PLAY_PID)"
echo "Send audio from macOS with: sy note C3 --network-send=:52800"

# Wait for user to stop
wait $NC_PID $PLAY_PID
