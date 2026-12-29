import random
THINGS = [("arrival", "the early ferry", "the noon ferry", "the late ferry"), ("arrival", "the archive", "the print shop", "the records desk"), ("arrival", "the downtown clinic", "the lakeside clinic", "the airport clinic"), ("arrival", "the first tour", "the second tour", "the evening tour"),
          ("budget", "the oak shelf", "the pine shelf", "the metal shelf"), ("budget", "the blue tent", "the green tent", "the canvas tent"), ("budget", "the desk lamp", "the floor lamp", "the clip lamp"), ("budget", "the big planter", "the round planter", "the hanging planter")]
NOTES = ["I'd like {x} best, then {y}. {Z} is my last choice.", "{X} if it works out. If not, {y}, and after that {z}.", "Leave {z} for last. Out of the other two I'd rather have {x}.", "I'm hoping for {x}. {Y} would be fine too, and I'd settle for {z}.",
         "{Z} only if there's nothing else. {Y} is okay, but {x} is the one I want.", "My order is {x}, {y}, {z}.", "I don't love {z}. {Y} is better, and {x} is better still.", "Try for {x}. {Y} is the backup, {z} is the backup to the backup."]
def ok(k, a, b, lim): return None not in (a, b, lim) and (a + b < lim if k == "arrival" else a + b <= lim)
def rule(r, k, want):
    while True:
        a, b = r.randrange(300, 1100, 5), r.randrange(5, 90, 5); gap = r.choice([0, 0, 5, 5, 10, 20, 40]); lim = a + b + (gap if want else -gap); v = [a, b, lim]
        if not want and r.random() < .25: v[r.choice([1, 2])] = None
        if ok(k, *v) == want: return v
def make():
    r = random.Random(20261228); out = []; plan = [0] * 80 + [1] * 100 + [2] * 120 + [3] * 100; r.shuffle(plan)
    for n, passing in enumerate(plan):
        k, *names = r.choice(THINGS); rank = r.sample(names, 3); order = r.sample(names, 3); good = set(r.sample(names, passing)); facts = {x: rule(r, k, x in good) for x in names}; x, y, z = rank; cap = lambda s: s[0].upper() + s[1:]
        note = r.choice(NOTES).format(x=x, y=y, z=z, X=cap(x), Y=cap(y), Z=cap(z)); letters = dict(zip(order, "ABC")); right = next((letters[i] for i in rank if i in good), "Q"); passes = [letters[i] for i in order if i in good]; wrong = r.choice("ABC") if n % 5 == 0 else None
        out.append(dict(n=n, kind=k, note=note, options=[(letters[i], i, facts[i]) for i in order], passes=passes, right=right, wrong=wrong, passes_wrong=[l for l in "ABC" if (l in passes) != (l == wrong)]))
    return out
ASK = ("Choose the best option for the note. A, B and C are options and Q asks for more information or another choice. Arrival must be strictly before closing. Spending is allowed at or below the limit. Unknown means it can't be chosen yet. "
       "Respect the order of preference among the options that can be done. If none can be done, choose Q. Reply with one letter only.")
def prompt(c, told=None):
    s = lambda v: "unknown" if v is None else str(v); L = [f"Note: {c['note']}", ""]
    for l, name, (a, b, lim) in c["options"]:
        L.append(f"{l}. {name}: " + (f"leave at minute {s(a)}, trip takes {s(b)} minutes, closes at minute {s(lim)}." if c["kind"] == "arrival" else f"price {s(a)}, shipping {s(b)}, spending limit {s(lim)}.") + ("" if told is None else " Checked: can be done." if l in told else " Checked: can't be done."))
    return "\n".join(L + ["Q. ask for more information or another choice", "", "Letter:"])
WAYS = {"open": lambda c: (prompt(c), "ABCQ"), "told": lambda c: (prompt(c, c["passes"]), "ABCQ"), "limited": lambda c: (prompt(c), "".join(c["passes"]) + "Q"), "both": lambda c: (prompt(c, c["passes"]), "".join(c["passes"]) + "Q"),
        "told-wrong": lambda c: (prompt(c, c["passes_wrong"]), "ABCQ") if c["wrong"] else None, "limited-wrong": lambda c: (prompt(c), "".join(c["passes_wrong"]) + "Q") if c["wrong"] else None}
