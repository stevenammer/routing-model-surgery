"""Show a model the parts of a long file that fit its task, in the same space as the start-and-end cut used today. No model needed."""
import math, re
STOP = set("a an and any are as at be been being but by can could did do does each file find for from give had has have how i if in into is it its list look me more most my name of on one open or our out please read say show some such tell than that the their them then there these they this those to up us use used using was we were what what's when where which who whom why will with would you your about answer question according document paper text txt md result results".split())

def head_and_tail(text, head=6000, tail=1500):  # today's rule, copied from malcolm/agent/free_first.py
    return text if len(text) <= head + tail else f"{text[:head]}\n[{len(text) - head - tail} characters left out here]\n{text[-tail:]}"

def stem(w):
    for end in ("ations", "ation", "ings", "ing", "ies", "ied", "ers", "er", "ed", "es", "s", "e"):
        if w.endswith(end) and len(w) - len(end) >= 4: return w[:-len(end)]
    return w
def words(t): return [stem(w) for w in re.findall(r"[a-z0-9]+", t.lower())]
def asked(goal):
    goal = re.sub(r"(?<!\w)~?/[\w./~-]+", " ", goal)
    return {stem(w) for w in re.findall(r"[a-z0-9]+", goal.lower()) if w not in STOP and (len(w) > 1 or w.isdigit())}

def pieces(text, size):
    """(start, end) of passages up to `size`, cut at line ends, or at sentence ends or spaces when a line is longer."""
    out, start = [], 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            window = text[start:end]
            cut = max(window.rfind("\n"), -1) + 1
            if cut < size // 3: cut = max(window.rfind(". "), window.rfind("? "), window.rfind("! ")) + 2
            if cut < size // 3: cut = window.rfind(" ") + 1
            if cut >= size // 3: end = start + cut
        out.append((start, end)); start = end
    return out

def best_parts(text, goal, room=7500, head=1200, tail=300, size=900, k1=1.2, b=0.5, near=0.3):
    if len(text) <= room: return text
    want = asked(goal); P = pieces(text, size); W = [words(text[s:e]) for s, e in P]; n = len(P); mean = sum(map(len, W)) / n or 1
    seen = {w: sum(w in set(x) for x in W) for w in want}
    if not any(seen.values()): return head_and_tail(text, room * 4 // 5, room // 5)  # nothing to look for: today's rule
    own = [sum(math.log(1 + (n - seen[w] + .5) / (seen[w] + .5)) * (c := x.count(w)) * (k1 + 1) / (c + k1 * (1 - b + b * len(x) / mean)) for w in want if seen[w]) for x in W]
    score = [own[i] + near * max(own[i - 1] if i else 0, own[i + 1] if i + 1 < n else 0) for i in range(n)]
    keep = {i for i, (s, e) in enumerate(P) if e <= head or s >= len(text) - tail}; used = sum(P[i][1] - P[i][0] for i in keep)
    for i in sorted(range(n), key=lambda i: (-score[i], i)):
        if score[i] <= 0: break
        cost = P[i][1] - P[i][0]
        if i not in keep and used + cost <= room - 400: keep.add(i); used += cost
    for i in range(n):  # words ran out before the space did: fill from the start
        cost = P[i][1] - P[i][0]
        if i not in keep and used + cost <= room - 400: keep.add(i); used += cost
    out, at = [], 0
    for i in sorted(keep):
        s, e = P[i]
        if s > at: out.append(f"\n[{s - at} characters left out here]\n")
        out.append(text[s:e]); at = e
    if at < len(text): out.append(f"\n[{len(text) - at} characters left out here]\n")
    return "".join(out)
