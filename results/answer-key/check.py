"""Recounts the page's numbers from the saved flips and the answer key. No model needed."""
import json, pathlib
here = pathlib.Path(__file__).resolve().parent; top = here.parents[1]
cuts = json.load(open(here / "cuts.json")); key = json.load(open(top / "answer-key" / "key.json")); page = (here / "README.md").read_text()
for panel in ("A", "B"):
    m = cuts["one"][panel]; swap = [x["all"] for x in m["swap"]["7"]]; dec = [x["all"] for x in m["arms"]["decision"]]
    assert m["right"] == [32, 32] and swap == [64] * 8 and dec == [64] * 7 + [0]
    assert max(x["all"] for x in m["arms"]["random_control"]) == 28
    assert all(x["all"] == 0 for a in ("no_op", "matched_control", "old_control") for x in m["arms"][a])
    assert [x["all"] for x in cuts["two"][panel]["swap"]["7"]] == [64] * 12
w = key["one"]["where"]; assert w["decision"]["sublayer"] == 5 and w["letter"]["sublayer"] == 7
for s in ("flips all 64 answers | **0**", "really written | **5**", "is written | 7 |", "up to 28 of 64", "stops working at step 7"): assert s in page, s
print("Answer-key page matches the saved flips and the key.")
