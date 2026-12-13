# Qwen4-35B-A3B on 2× RTX 3090 · Full GPU KV

![LLMRig serving two Qwen4 replicas at 611.0 tok/s combined](assets/llmrig.png)

**611.0 tok/s combined** across eight coding tasks on December 13, 2026. My fastest individual response averaged **336.8 tok/s**. Each card ran one independent replica with a **262,144-token context**. Each GPU held its own model and full main KV cache in VRAM. The separate N-gram embedding table still used NVMe and the host file cache.

[Raw results](results/2026-12-13.json) · [Placement logs](results/placement.txt) · [Eight prompts](bench/prompts.json) · [Other dual GPU profile](https://github.com/saitakarcesme/Qwen4-35B-A3B-2x3090-Hybrid-KV) · [Single GPU](https://github.com/saitakarcesme/Qwen4-35B-A3B-1x3090)

## What I measured

The two servers pulled from one queue. When one finished a response, it took the next task. Together they generated **79,184 completion tokens in 129.6 seconds**. The clock ran from the start of the queue until the last response finished, including prompt processing and thinking. Both models were loaded before timing began.

| Task | GPU | Output tokens | Seconds | tok/s |
|---|---:|---:|---:|---:|
| Pelican | 1 | 26,139 | 81.0 | 322.5 |
| Hexagon | 0 | 8,287 | 29.9 | 277.5 |
| Solar | 0 | 6,053 | 21.1 | 287.5 |
| Island | 0 | 8,337 | 28.4 | 294.0 |
| Snake | 0 | 10,558 | 36.0 | 293.6 |
| Landing | 1 | 10,133 | 30.1 | 336.8 |
| Pendulum | 1 | 6,129 | 18.5 | 332.1 |
| Galaxy | 0 | 3,548 | 12.2 | 291.6 |

All eight responses finished with `stop`. The table shows each response's wall-clock rate. Rows overlap in time. The combined rate measures capacity for simultaneous requests. Each prompt was short, so a nearly full 262K window may perform differently. This benchmark measures speed only.

## Hardware and model

- Two 24 GiB RTX 3090s, Core i5-14400F, 32 GB DDR4, Kingston NV3 NVMe, Linux.
- [llamAmpere v0.8.2.3](https://github.com/JakeATX/llamAmpere/releases/tag/v0.8.2.3), Linux x86-64 CUDA 12 server, build `f1e5de731`.
- [ATX 4.6 bpw weights](https://huggingface.co/jakeatx/Qwen4-35B-A3B-ATX-24GB-4.6bpw-GGUF) and the [IQ4_NL PLE companion](https://huggingface.co/jakeatx/Qwen4-35B-A3B-ATX-Companions-GGUF), about 32 GB total on disk. Both processes read the same files.
- Adaptive MTP, Flash Attention, SJ-KVaRN 4-bit K and V, high reasoning effort and one slot per GPU.

I started GPU 0 with at least 22,600 MiB free and used an idle GPU 1. The engine reported GPU placement for every main KV cell on both cards. Both MTP draft windows were 249,856 positions. The draft window only affects speculation. Both target servers reported 262,144 tokens per slot. I warmed the PLE file twice before measuring, with both servers loaded. GPU 1 was already warm from the earlier hybrid test.

## Run locally

Install the NVIDIA driver, Python 3.10+, Bash, curl, iproute2 and the Hugging Face CLI. Extract the server and its bundled libraries together. Choose a directory on a local SSD. The downloader pins both revisions and checks their SHA-256 digests.

```bash
export LLAMA_SERVER=/path/to/llamAmpere/llama-server
export MODEL_DIR="$HOME/models/qwen4-35b-a3b/jakeatx-atx-24gb-4.6bpw"
./download.sh
CHECK_ONLY=1 ./serve.sh
./serve.sh
```

The launcher leaves existing services alone. It checks the actual KV placement in each startup log and verifies both context sizes through `/props`. A different memory budget or runtime version can change placement. If a check fails, inspect `gpu0.log` and `gpu1.log` and use the matching profile. Ctrl+C stops both child servers.

| GPU | OpenAI-compatible base URL | Main KV |
|---|---|---|
| 0 | `http://127.0.0.1:18026/v1` | VRAM |
| 1 | `http://127.0.0.1:18025/v1` | VRAM |

Use model ID `qwen4-35b-a3b`. Send simultaneous requests to separate endpoints. A client pointed at just one endpoint uses one GPU.

## Reproduce the benchmark

In another terminal, run the following from the repository root. The first command checks the published numbers offline. The second runs the same queue and writes timings to a new file.

```bash
python3 bench/run.py
python3 bench/run.py --run my-run.json
```

The runner uses a 32,768-token **output limit** inside each 262,144-token context. It records timings, token counts and text lengths without saving model responses. Output lengths, background usage and cache state varied between profiles, so the two headline rates alone cannot isolate the effect of KV placement.
