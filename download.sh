#!/usr/bin/env bash
set -euo pipefail
dir=${MODEL_DIR:-"$HOME/models/qwen4-35b-a3b/jakeatx-atx-24gb-4.6bpw"}
manifest="$(realpath "$(dirname "$0")/SHA256SUMS")"
hf download jakeatx/Qwen4-35B-A3B-ATX-24GB-4.6bpw-GGUF Qwen4-35B-A3B-ATX-24GB-4.6bpw.gguf --revision 2d760a80bc47e4dbbd47936dc268722a4a4fc822 --local-dir "$dir"
hf download jakeatx/Qwen4-35B-A3B-ATX-Companions-GGUF qwen4_ple_iq4_nl.gguf --revision e6c8d609705259e6bf08d5279403207172a1158f --local-dir "$dir"
cd "$dir"
sha256sum --check "$manifest"
