"""The task, shared by build and cut. Tokens: BOS, rule, five body slots, a fixed last slot."""
import itertools, random
RULES = ("p", "q"); FILL = ("u", "v", "w")
def rule(tokens):
    """The plain-Python rival: what the program is supposed to do."""
    human = "x" in tokens[2:] and "y" in tokens[2:]
    return "A" if human == (tokens[1] == "p") else "B"
def body(state, rng):
    slots = [rng.choice(FILL) for _ in range(5)]
    i, j = rng.sample(range(5), 2)
    slots[i] = "x"
    if state: slots[j] = "y"
    return slots, i, j
def panel(seed):
    """8 families x 2 paraphrases x 4 conditions = 64. Both states of a paraphrase share their layout."""
    rng = random.Random(seed); rows = []
    for fam in range(8):
        for pair in (0, 1):
            st = rng.getstate()
            for r, s in itertools.product((0, 1), (0, 1)):
                rng.setstate(st); slots, i, j = body(s, rng)
                rows.append(dict(family=fam, pair=pair, rule=r, state=s, tokens=["BOS", RULES[r]] + slots + ["w"]))
    return rows
