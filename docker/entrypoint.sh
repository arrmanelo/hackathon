#!/usr/bin/env bash
# Запускает llama-server с моделью и HTTP-сервис репетитора на порту 8000.
set -euo pipefail

if [ ! -s "${MODEL_PATH}" ]; then
  echo "Нет модели ${MODEL_PATH}: положите GGUF-файл в models/model.gguf (см. README)" >&2
  exit 1
fi

LLAMA_BIN="${LLAMA_BIN:-/app/llama-server}"
command -v "${LLAMA_BIN}" >/dev/null 2>&1 || LLAMA_BIN="$(command -v llama-server)"

"${LLAMA_BIN}" -m "${MODEL_PATH}" --host 127.0.0.1 --port 8081 \
  -t "${LLAMA_THREADS}" -np 1 -c 3072 -b 128 -ub 32 --no-repack --ctx-checkpoints 0 --cache-ram 0 --log-disable &

# ждём, пока модель загрузится (лимит по ТЗ — 60 секунд)
for _ in $(seq 1 60); do
  if curl -sf http://127.0.0.1:8081/health >/dev/null; then
    exec python3 -m uvicorn app.server:app --host 0.0.0.0 --port 8000
  fi
  kill -0 "$!" 2>/dev/null || exit 1
  sleep 1
done

echo "llama-server не загрузил GGUF за 60 секунд" >&2
exit 1
