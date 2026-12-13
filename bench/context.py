import json
from urllib.request import urlopen

def check_context(ports):
    for port in ports:
        with urlopen(f'http://127.0.0.1:{int(port)}/props',timeout=10) as response:
            data=json.load(response)
        n=data.get('default_generation_settings',{}).get('n_ctx',0)
        if not n or n<262144 or data.get('total_slots')!=1:
            raise RuntimeError(f'{port}: expected at least 262144 tokens per slot and one slot, got {n} tokens')
        print(f'{port}: {n} tokens, one slot',flush=True)

if __name__ == "__main__":
    check_context([18025, 18026])
