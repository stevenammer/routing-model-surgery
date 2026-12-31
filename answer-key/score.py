import json
key = json.load(open("key.json")); cuts = json.load(open("cuts.json")); noise = json.load(open("noise.json"))
def first(f, n=1): return next((b for b, x in enumerate(f) if x["all"] >= n), None)
def onset(f): return next((b for b in range(len(f) - 1) if f[b]["all"] >= 12 and f[b + 1]["all"] >= 12), None)
def usable(m):
    worst = lambda a: max(x["all"] for x in m["arms"][a])
    return min(m["right"]) >= 29 and worst("no_op") == 0 and worst("matched_control") < 4 and worst("random_control") < 4 and worst("old_control") < 12
def main():
    for name in ("one", "two"):
        w = key[name]["where"]
        print("=== program", name, "key sublayers:", {k: v["sublayer"] for k, v in w.items()})
        for panel in ("A", "B"):
            m = cuts[name][panel]; s = m["swap"]["7"]
            print(panel, "right", m["right"], "usable", usable(m))
            print("  swap at last token, flips by sublayer:", [x["all"] for x in s], "first", first(s), "onset", onset(s))
            for a, f in m["arms"].items():
                print(f"  {a:16s}", [x["all"] for x in f], "onset", onset(f))
            print("  by direction, swap (0->1 | 1->0):", [(x["from_state0"], x["from_state1"]) for x in s])
            print("  by direction, decision edit:", [(x["from_state0"], x["from_state1"]) for x in m["arms"]["decision"]])
            other = {p: max(x["all"] for x in m["swap"][p]) for p in m["swap"] if p != "7"}
            print("  most flips from swapping another position:", other)
    print("=== noise (program one, panel A)")
    for sg in sorted({r["sigma"] for r in noise}):
        R = [r for r in noise if r["sigma"] == sg]
        print(sg, "right", [sum(r["right"]) for r in R], "usable", [usable(r) for r in R], "swap first", [first(r["swap"]["7"], 12) for r in R],
              "decision first", [first(r["arms"]["decision"], 12) for r in R], "letter onset", [onset(r["arms"]["letter"]) for r in R])

if __name__ == "__main__": main()
