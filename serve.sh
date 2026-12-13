#!/usr/bin/env bash
# One local server per card. Start only when both GPUs are available.
set -euo pipefail
cd "$(dirname "$0")"
engine=${LLAMA_SERVER:-"$HOME/.t3/projects/models-2/engines/prebuilt/llamAmpere/llamampere-v0.8.2.3-linux-x86_64-cuda12-server/llama-server"}
dir=${MODEL_DIR:-"$HOME/models/qwen4-35b-a3b/jakeatx-atx-24gb-4.6bpw"}
model="$dir/Qwen4-35B-A3B-ATX-24GB-4.6bpw.gguf"
ple="$dir/qwen4_ple_iq4_nl.gguf"
[[ -x $engine && -s $model && -s $ple ]] || { echo 'Check LLAMA_SERVER and MODEL_DIR.' >&2; exit 1; }
declare -a children=()
cleanup() {
  trap - EXIT INT TERM
  for pid in "${children[@]}"; do kill "$pid" 2>/dev/null || true; done
  for pid in "${children[@]}"; do wait "$pid" || true; done
}
trap cleanup EXIT
trap 'exit 130' INT TERM
for gpu in 0 1; do
  port=$((18026-gpu))
  extra=()
  expected='keeps every cell on the GPU'
  if (( gpu == 0 )); then
    extra=(-ub 512 -ubd 512 -b 1024 -cram 0 -fitt 500)
  fi
  cmd=("$engine" -m "$model" --ple "$ple" -ngl 99 -c 262144 -fitc 262144 -np 1 -fa on
       -ctk sjkvarn4 -ctv sjkvarn4 --spec-type draft-mtp-adaptive --host 127.0.0.1
       --port "$port" --alias qwen4-35b-a3b --jinja --reasoning-effort high "${extra[@]}")
  if [[ ${CHECK_ONLY:-0} == 1 ]]; then
    printf 'CUDA_VISIBLE_DEVICES=%d ' "$gpu"; printf '%q ' "${cmd[@]}"; echo
    continue
  fi
  if ss -H -ltn "sport = :$port" | grep -q .; then echo "Port $port busy" >&2; exit 1; fi
  log="gpu$gpu.log"
  CUDA_VISIBLE_DEVICES="$gpu" "${cmd[@]}" >"$log" 2>&1 &
  pid=$!
  children+=("$pid")
  for i in {1..120}; do
    kill -0 "$pid" 2>/dev/null || { tail -12 "$log" >&2; exit 1; }
    if curl --max-time 2 -sf "http://127.0.0.1:$port/health" >/dev/null; then break; fi
    sleep 1
  done
  curl --max-time 4 -fsS "http://127.0.0.1:$port/health" >/dev/null
  grep -Fq "$expected" "$log" || { echo "Unexpected KV placement. Expected $expected in $log. See README." >&2; exit 1; }
  echo "GPU $gpu ready on 127.0.0.1:$port"
done
if [[ ${CHECK_ONLY:-0} == 1 ]]; then exit 0; fi
python3 bench/context.py
python3 bench/warm.py "$ple"
python3 bench/warm.py "$ple"
echo 'Both replicas ready. Ctrl+C stops both.'
wait -n "${children[@]}"
