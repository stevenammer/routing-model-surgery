"""After the locked test, not part of it: the same 30 jobs once through the branch's own call, unchanged. Only checks and hand-ups are stubs."""
import json, os, sys, tempfile, time
sys.path[:0] = [os.path.expanduser("~/worktrees/malcolm-find"), os.path.expanduser("~/agents")]
from malcolm.agent import free_first as F, loop_worker as lw
from malcolm.queue.task_queue import TaskQueue
from jobs import J, lay
lay(); right = up_n = 0
for j in J:
    ups = []
    def call(lane, prompt):
        if "checking another model's finished answer" in prompt: return F.Reply(lane, "stub", '{"ok": true, "reason": "not checked"}')
        if lane != F.ORACLE: ups.append(lane); return F.Reply(lane, "stub", "RESULT: HANDED UP")
        try: return F._oracle(prompt)
        except Exception as e: ups.append(str(e)); raise
    t = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        q = TaskQueue(tmp + "/t.db"); q.enqueue(j["goal"], "generic"); lw.LoopWorker(q, free_first=lambda g, log: F.FreeFirst(g, call=call, log=log))._execute_task(q.claim_next()); got = q.get_task(1) if isinstance(q.get_task(1), dict) else None
        import sqlite3; c = sqlite3.connect(tmp + "/t.db"); st, a = c.execute("select status, result from tasks").fetchone()
    ok = st == "done" and not ups and bool(j["ok"](a or "")); right += ok; up_n += bool(ups)
    print(j["id"], "|", "RIGHT" if ok else "handed up" if ups else "wrong", "|", round(time.time() - t), "s |", ups[:1], repr((a or "")[:110]), flush=True)
print(f"right {right} of {len(J)}, handed up {up_n}")
