#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

PYTHON_BIN="${PYTHON_BIN:-/home/rtx5090/program/miniconda3/envs/cosyvoice/bin/python}"
COSYVOICE_REPO="${COSYVOICE_REPO:-/home/rtx5090/data/wy/LLM/CosyVoice}"
COSYVOICE3_MODEL_DIR="${COSYVOICE3_MODEL_DIR:-}"
COSYVOICE3_BASE_MODEL_DIR="${COSYVOICE3_BASE_MODEL_DIR:-/home/rtx5090/data/wy/LLM/CosyVoice/pretrained_models/Fun-CosyVoice3-0.5B}"
COSYVOICE3_LLM_CHECKPOINT="${COSYVOICE3_LLM_CHECKPOINT:-/home/rtx5090/data/wy/LLM/CosyVoice/model/cosyvoice3/llm/torch_ddp/epoch_11_whole.pt}"
COSYVOICE3_RUNTIME_MODEL_DIR="${COSYVOICE3_RUNTIME_MODEL_DIR:-/tmp/cosyvoice3tts_runtime}"
COSYVOICE3_HOST="${COSYVOICE3_HOST:-127.0.0.1}"
COSYVOICE3_PORT="${COSYVOICE3_PORT:-9903}"
COSYVOICE3_INSTRUCT_PREFIX="${COSYVOICE3_INSTRUCT_PREFIX:-You are a helpful assistant.<|endofprompt|>}"
FFMPEG_BIN="${FFMPEG_BIN:-ffmpeg}"

if [[ -n "$COSYVOICE3_MODEL_DIR" ]]; then
  exec "$PYTHON_BIN" scripts/cosyvoice3tts_server.py \
    --host "$COSYVOICE3_HOST" \
    --port "$COSYVOICE3_PORT" \
    --cosyvoice-repo "$COSYVOICE_REPO" \
    --model-dir "$COSYVOICE3_MODEL_DIR" \
    --instruct-prefix "$COSYVOICE3_INSTRUCT_PREFIX" \
    --ffmpeg-bin "$FFMPEG_BIN"
fi

exec "$PYTHON_BIN" scripts/cosyvoice3tts_server.py \
  --host "$COSYVOICE3_HOST" \
  --port "$COSYVOICE3_PORT" \
  --cosyvoice-repo "$COSYVOICE_REPO" \
  --base-model-dir "$COSYVOICE3_BASE_MODEL_DIR" \
  --llm-checkpoint "$COSYVOICE3_LLM_CHECKPOINT" \
  --runtime-model-dir "$COSYVOICE3_RUNTIME_MODEL_DIR" \
  --instruct-prefix "$COSYVOICE3_INSTRUCT_PREFIX" \
  --ffmpeg-bin "$FFMPEG_BIN"
