"""Real server: start a long overnight answer, have a person ask 8 seconds in, and time how long the person waits."""
import os, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/worktrees/malcolm-find"))
import keyring, requests
from malcolm.agent import free_first as F
from malcolm.plugins import oracle_priority_gate as G
from malcolm.plugins.llm_client.routing import oracle_endpoint
k = keyring.get_password("ammer-agents", "oracle-llm-api-key"); out = {}
LONG = "\n".join(f"Line {i}: the hallway light was replaced on schedule." for i in range(900))[:22000]
def job(p):
    t = time.time()
    try: F._oracle(p); out["job"] = "finished"
    except Exception as e: out["job"] = str(e)
    out["job_s"] = round(time.time() - t, 1)
def ask(): return requests.post(oracle_endpoint().rstrip("/") + "/v1/chat/completions", timeout=60, headers={"Authorization": f"Bearer {k}"} if k else {}, json={"model": "lfm2.5-8b-a1b-q4_0", "messages": [{"role": "user", "content": "Say hi."}, {"role": "assistant", "content": "<think>\n</think>\n"}], "max_tokens": 20}).json()["choices"][0]["message"]["content"]
STORY = F.job_prompt("Write a 500-word story about a lost umbrella.", []); FILE = "Read this and write a 300-word report.\n" + LONG[: F.MAX_ORACLE_CHARS - 200]
for name, p, wait in (("writing", STORY, 8), ("writing", STORY, 25), ("silently reading", FILE, 5)):
    print(name, end=": "); th = threading.Thread(target=job, args=(p,)); th.start(); time.sleep(wait); t = time.time()
    print("person asked after", wait, "s | got", repr(G.call_as_interactive("test", ask)), "in", round(time.time() - t, 1), "s", end=" | "); th.join(); print(out, flush=True)
