"""Whole jobs through the overnight worker's own loop, three ways. Only the Oracle server is used; anything it hands up is counted as handed up."""
import json, os, sys, tempfile, time
sys.path[:0] = [os.path.expanduser("~/worktrees/malcolm-find"), os.path.expanduser("~/agents")]
import keyring, requests
from malcolm.agent import free_first as F, loop_worker as lw
from malcolm.plugins.llm_client.routing import oracle_endpoint
from malcolm.plugins.oracle_priority_gate import call_as_background
from malcolm.queue.task_queue import TaskQueue
from jobs import J, lay
lay(); E = oracle_endpoint().rstrip("/"); k = keyring.get_password("ammer-agents", "oracle-llm-api-key"); HD = {"Authorization": f"Bearer {k}"} if k else {}
WAYS = ["today", "opens", "opens, thinks"]; real = lw.next_named_file; few = [a for a in sys.argv[1:]]; OUT = "smoke.jsonl" if few else "rows.jsonl"; done = {(d["id"], d["way"], d["rep"]) for d in map(json.loads, open(OUT))} if os.path.exists(OUT) and not few else set()
class Busy(Exception): pass
def lane_for(way, seen):
    def call(lane, prompt):
        if "checking another model's finished answer" in prompt: return F.Reply(lane, "stub", '{"ok": true, "reason": "not checked in this test"}')
        if lane != F.ORACLE: seen.append({"up": lane}); return F.Reply(lane, "stub", "RESULT: HANDED UP")
        M = [{"role": "user", "content": prompt}] + ([] if way.endswith("thinks") else [{"role": "assistant", "content": "<think>\n</think>\n"}])
        for _ in range(240):
            t = time.time(); resp = call_as_background(lambda: requests.post(E + "/v1/chat/completions", headers=HD, timeout=180, json={"model": "lfm2.5-8b-a1b-q4_0", "messages": M, "max_tokens": 900, "temperature": 0.2, "seed": 100 + rep}))
            if resp is not None: break
            time.sleep(30)  # someone is using it
        else: raise Busy("server busy for two hours")
        resp.raise_for_status(); d = resp.json(); c = d["choices"][0]; raw = c["message"].get("content") or ""; seen.append({"s": round(time.time() - t, 1), "wrote": d["usage"]["completion_tokens"], "end": c["finish_reason"], "raw": raw[:1500]}); return F.Reply(lane, "lfm", raw)
    return call
for rep in ((1,) if few else (1, 2, 3)):
  for n, j in enumerate(J):
      if few and j["id"] not in few: continue
      for way in WAYS[(n + rep) % 3:] + WAYS[:(n + rep) % 3]:
          if (j["id"], way, rep) in done: continue
          lw.next_named_file = real if way != "today" else (lambda *a: ""); seen = []; t = time.time()
          with tempfile.TemporaryDirectory() as tmp:
              q = TaskQueue(tmp + "/t.db"); q.enqueue(j["goal"], "generic"); w = lw.LoopWorker(q, free_first=lambda g, log: F.FreeFirst(g, call=lane_for(way, seen), log=log)); task = q.claim_next(); w._execute_task(task); got = q.get_task(task["id"]); ev = [e["event_type"] for e in q.get_events(task["id"], limit=300)]
          a = got["result"] or ""; up = any("up" in s for s in seen); row = {"id": j["id"], "rep": rep, "way": way, "status": got["status"], "answer": a[:1500], "up": up, "right": got["status"] == "done" and not up and bool(j["ok"](a)), "opened": ev.count("file_opened"), "refused": ev.count("tool_refused"), "calls": seen, "s": round(time.time() - t), "error": (got.get("last_error") or "")[:200]}
          open(OUT, "a").write(json.dumps(row) + "\n"); print(rep, j["id"], "|", way, "|", "RIGHT" if row["right"] else "handed up" if up else "wrong", "|", row["s"], "s |", repr(a[:90]), flush=True)
print("finished")
