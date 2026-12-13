"""Rerun the eight tasks locally. Only timing and usage data are saved."""
import json, time, urllib.request

def run_one(profile, prompt_text):
    body = {"model": profile["model"], "messages": [{"role": "user", "content": prompt_text}],
            "max_tokens": profile["max_tokens"], "stream": True,
            "stream_options": {"include_usage": True}, **profile["extra"]}
    req = urllib.request.Request(profile["url"], json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer " + profile["key"]})
    start = time.monotonic()
    first = first_answer = None
    reasoning, content, usage, finish = [], [], None, None
    with urllib.request.urlopen(req, timeout=7200) as response:
        for raw in response:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices", []):
                delta = choice.get("delta", {})
                now = time.monotonic()
                if delta.get("reasoning_content"):
                    first = first or now
                    reasoning.append(delta["reasoning_content"])
                if delta.get("content"):
                    first = first or now
                    first_answer = first_answer or now
                    content.append(delta["content"])
                finish = choice.get("finish_reason") or finish
    end = time.monotonic()
    text = "".join(content)
    # Some servers leave the think block inline instead of in reasoning_content.
    if "</think>" in text and not reasoning:
        head, _, text = text.partition("</think>")
        reasoning = [head.replace("<think>", "")]
    completion = (usage or {}).get("completion_tokens")
    decode_start = first or start
    return {
        "wall_s": round(end - start, 1),
        "ttft_s": round((first or end) - start, 2),
        "answer_start_s": round((first_answer or end) - start, 1),
        "completion_tokens": completion,
        "prompt_tokens": (usage or {}).get("prompt_tokens"),
        "decode_tok_s": round(completion / max(end - decode_start, 1e-6), 1) if completion else None,
        "e2e_tok_s": round(completion / (end - start), 1) if completion else None,
        "finish": finish,
        "reasoning_chars": len("".join(reasoning)),
        "answer_chars": len(text),
    }
