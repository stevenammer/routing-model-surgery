"""After the locked test, not part of it: does thinking leave room for longer answers? Uses the branch's real call."""
import os, sys, time
sys.path.insert(0, os.path.expanduser("~/worktrees/malcolm-find"))
from malcolm.agent import free_first as F
print(F.__file__)
JOBS = ["Write a 150-word welcome note for new members of a garden club.", "Write a 300-word article on how to choose a first bicycle.",
 "Write 20 short tips for keeping a kitchen tidy, one per line.", "Write a one-page packing guide for a weekend camping trip, with headings.",
 "Write a 500-word story about a lost umbrella.", "Name a tool that is not a hammer. One word."]
for g in JOBS:
    for n in (1, 2):
        t = time.time()
        try: a = F._oracle(F.job_prompt(g, [])).text; s = f"finished, {len(a.split())} words"
        except Exception as e: s = f"handed up: {str(e)[:80]}"
        print(n, g[:50], "|", s, "|", round(time.time() - t), "s", flush=True)
