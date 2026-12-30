#!/bin/bash
# Run only as a private, admin-only Sprite service on the controller.
set -eu
umask 077
cd "$HOME/.parallax-hackmas/studio"
export DATA_DIR="$HOME/.parallax-hackmas/history"
export WASI_HOME="$HOME/.parallax-hackmas/runtime"
export MODEL_PROVIDER=gguf GGUF_PATH="$PWD/qwen.gguf"
export MAX_JOBS=1 MAX_TOTAL_JOBS=12 JOB_SECONDS=600 CONCURRENCY=1
export ENABLE_HOSTED=no ENABLE_FLY=no SPRITE_ADMIN_ONLY=yes
export SPRITE_CONNECTOR=parallax-public GITHUB_ALLOWLIST=jkoppel/QuixBugs,debjit02-rgb/Parallax
: "${PUBLIC_HOST:?Set the private service hostname}"
export GGUF_COMPACT=yes
# Explicit opt-in. Never install an org credential in this service.
if [ "${PRIVATE_POOL:-no}" = yes ]; then
  : "${POOL_TOKEN_FILE:?Provide a read/exec-only grant for the three named workers}"
  : "${FLY_ORG:?Pin the organization}"
  export ENABLE_FLY=yes FLY_WORKER_POOL=qr MAX_SPRITES=8 CONCURRENCY=3
  "$HOME/.parallax-hackmas/env/bin/python3" -c 'from lab.hosted import credentials; credentials()'
fi
exec "$HOME/.parallax-hackmas/env/bin/python3" -u studio.py --port 8765
