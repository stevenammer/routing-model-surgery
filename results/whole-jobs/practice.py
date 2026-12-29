"""Practice only, on the OLD 18 file jobs: does fixing the example in the prompt get the small model to open the file by itself?"""
import json, os, re, sys, tempfile, time
sys.path[:0] = [os.path.expanduser("~/research/whole-jobs"), os.path.expanduser("~/worktrees/malcolm-find"), os.path.expanduser("~/agents")]
import keyring, requests
from malcolm.agent import free_first as F, loop_worker as lw
from malcolm.plugins.llm_client.routing import oracle_endpoint
from malcolm.plugins.oracle_priority_gate import call_as_background
from malcolm.queue.task_queue import TaskQueue
from jobs import J, lay
lay(); E = oracle_endpoint().rstrip("/"); k = keyring.get_password("ammer-agents", "oracle-llm-api-key"); HD = {"Authorization": f"Bearer {k}"} if k else {}
OLD = 'If you need the file the task names, reply instead with one line: ACT: read_file | {"path": "/full/path"}'
def fix(way, prompt, goal):
    assert OLD in prompt
    if "<notes>" in prompt: return prompt.replace("\n\n" + OLD, "")  # it has the file now, so stop telling it to ask
    path = re.search(r"~/\S+\.txt", goal)[0]
    if way.startswith("other example"): new = 'If you haven\'t read the file yet, don\'t answer. Ask for it with one line that has the path from the task, like this: ACT: read_file | {"path": "~/notes/groceries.txt"}'
    else: new = f'If you haven\'t read the file yet, don\'t answer. Reply with only this line: ACT: read_file | {{"path": "{path}"}}'
    return prompt.replace(OLD, new)
WAYS = ["other example", "real path", "real path, thinks"]; lw.next_named_file = lambda *a: ""
for rep in (1, 2):
    for j in J:
        if "file" not in j: continue
        for way in WAYS:
            seen = []
            def call(lane, prompt):
                if "checking another model's finished answer" in prompt: return F.Reply(lane, "stub", '{"ok": true, "reason": "x"}')
                if lane != F.ORACLE: seen.append({"up": lane}); return F.Reply(lane, "stub", "RESULT: HANDED UP")
                M = [{"role": "user", "content": fix(way, prompt, j["goal"])}] + ([] if way.endswith("thinks") else [{"role": "assistant", "content": "<think>\n</think>\n"}])
                while True:
                    t = time.time(); r = call_as_background(lambda: requests.post(E + "/v1/chat/completions", headers=HD, timeout=240, json={"model": "lfm2.5-8b-a1b-q4_0", "messages": M, "max_tokens": 2400 if way.endswith("thinks") else 900, "temperature": 0.2, "seed": 200 + rep}))
                    if r is not None: break
                    time.sleep(20)
                r.raise_for_status(); c = r.json()["choices"][0]; raw = c["message"].get("content") or ""; seen.append({"s": round(time.time() - t, 1), "end": c["finish_reason"], "raw": raw[:600]}); return F.Reply(lane, "lfm", raw)
            t = time.time()
            with tempfile.TemporaryDirectory() as tmp:
                q = TaskQueue(tmp + "/t.db"); q.enqueue(j["goal"], "generic"); task = q.claim_next(); lw.LoopWorker(q, free_first=lambda g, log: F.FreeFirst(g, call=call, log=log))._execute_task(task); got = q.get_task(task["id"])
            a = got["result"] or ""; up = any("up" in s for s in seen); read = sum('ACT:' in s.get("raw", "") for s in seen)
            row = dict(id=j["id"], rep=rep, way=way, right=got["status"] == "done" and not up and bool(j["ok"](re.sub("[\u202f\u00a0\u2009]", " ", a))), up=up, calls=seen, answer=a[:600], s=round(time.time() - t))
            open("practice.jsonl", "a").write(json.dumps(row) + "\n"); print(rep, j["id"], "|", way, "|", "RIGHT" if row["right"] else "up" if up else "wrong", "|", len(seen), "calls |", row["s"], "s |", repr(a[:70]), flush=True)
print("finished")
