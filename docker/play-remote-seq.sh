#!/bin/bash
# play-remote-seq.sh - Render a sequence on remote macOS and play it locally
#
# Usage: ./play-remote-seq.sh <path-to-sequence.yml>

if [ -z "$1" ]; then
    echo "Usage: $0 <path-to-sequence.yml>"
    echo "Example: $0 ../examples/hello-world.yml"
    exit 1
fi

SEQ_FILE="$1"
SEQ_NAME=$(basename "$SEQ_FILE" .yml)
REMOTE_OUTPUT_DIR="/tmp/saysynth_render_$$"
LOCAL_OUTPUT_DIR="/tmp/saysynth_local_$$"

if [ ! -f "$SEQ_FILE" ]; then
    echo "❌ Error: Sequence file not found: $SEQ_FILE"
    exit 1
fi

echo "🎵 Rendering sequence: $SEQ_NAME on saysynth-macos..."

# Step 1: Copy sequence file to remote
echo "📤 Uploading sequence file..."
scp "$SEQ_FILE" saysynth-macos:/tmp/sequence.yml >/dev/null 2>&1

# Step 2: Render sequence on remote
echo "🎹 Rendering tracks remotely..."
ssh saysynth-macos "cd ~/saysynth-workspace && source .venv/bin/activate && mkdir -p $REMOTE_OUTPUT_DIR && sy seq render /tmp/sequence.yml --output-dir $REMOTE_OUTPUT_DIR --wait" 2>&1 | grep -E "▶️|🛑|sequence" >&2

# Step 3: Download rendered files
echo "📥 Downloading rendered audio files..."
mkdir -p "$LOCAL_OUTPUT_DIR"
scp "saysynth-macos:$REMOTE_OUTPUT_DIR/*.aiff" "$LOCAL_OUTPUT_DIR/" >/dev/null 2>&1

# Step 4: Play all files simultaneously
AUDIO_FILES=("$LOCAL_OUTPUT_DIR"/*.aiff)
NUM_FILES=${#AUDIO_FILES[@]}

if [ $NUM_FILES -eq 0 ]; then
    echo "❌ Error: No audio files were generated"
    exit 1
fi

echo "🔊 Playing $NUM_FILES tracks simultaneously..."

# Start all audio files in background
for file in "${AUDIO_FILES[@]}"; do
    afplay "$file" &
done

# Wait for all background processes to finish
wait

# Cleanup
echo "🧹 Cleaning up..."
rm -rf "$LOCAL_OUTPUT_DIR"
ssh saysynth-macos "rm -rf $REMOTE_OUTPUT_DIR /tmp/sequence.yml" >/dev/null 2>&1

echo "✅ Done!"
