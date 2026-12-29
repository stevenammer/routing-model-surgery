"""Same-count recipients. Each family has its own lead and table heading."""
from collections import Counter
from itertools import product
import re
from unittest.mock import patch

from v2 import fixtures
from v9 import atlas
from v11 import single

FAMILIES = {"A": range(700, 708), "B": range(720, 728), "D": range(740, 744)}
FRAMES = {
    "A": [
        ("anvil", "The operator needs {req} for this run.", "Tool room log"),
        ("bolt", "Set aside {req} for the next order.", "Rack survey"),
        ("clamp", "This repair takes {req}.", "Kit contents"),
        ("drill", "The plan relies on {req}.", "Workshop register"),
        ("file", "Our crew must have {req}.", "Trailer stock"),
        ("hammer", "We can proceed only with {req}.", "Console printout"),
        ("iron", "The client specified {req}.", "Dispatch notes"),
        ("jack", "To finish the assembly, secure {req}.", "Bin inspection"),
    ],
    "B": [
        ("knife", "The technician requested {req}.", "Field survey"),
        ("lathe", "This batch demands {req}.", "Service cart manifest"),
        ("mold", "Production here requires {req}.", "Cabinet audit"),
        ("nail", "The installation hinges on {req}.", "Loadout record"),
        ("press", "Only start the line if you have {req}.", "Panel indicators"),
        ("rivet", "The contract stipulates {req}.", "Operator logbook"),
        ("saw", "Provide {req} to handle this assignment.", "Shop floor summary"),
        ("tap", "The mechanic needs access to {req}.", "Crate listing"),
    ],
    "D": [
        ("valve", "Please locate {req} for this build.", "Field notes"),
        ("wheel", "The setup instructions specify {req}.", "Store room tally"),
        ("wire", "Fitting this part takes {req}.", "Supply audit"),
        ("wrench", "The project depends on having {req}.", "Warehouse scan"),
    ],
}


# (seed offset in thousands, fixture pair). Selected offline for fresh V12
# layouts, equal token spans and equal state counts per displayed pattern.
PAIRS = {
    "A": [((10, 4), (23, 5)), ((12, 5), (19, 2)), ((20, 7), (25, 1)), ((4, 0), (11, 1)),
          ((2, 0), (7, 4)), ((39, 7), (62, 4)), ((0, 0), (41, 2)), ((15, 0), (43, 5))],
    "B": [((4, 2), (46, 6)), ((0, 2), (2, 4)), ((2, 7), (23, 6)), ((20, 1), (54, 2)),
          ((25, 3), (30, 3)), ((10, 0), (43, 5)), ((8, 4), (99, 5)), ((16, 1), (34, 0))],
    "D": [((47, 0), (126, 1)), ((1, 1), (116, 3)), ((128, 3), (149, 1)), ((11, 6), (33, 1))],
}


def recipients(panel):
    for family, frame, pairs in zip(FAMILIES[panel], FRAMES[panel], PAIRS[panel], strict=True):
        domain, lead, heading = frame
        for pair, (salt, source) in enumerate(pairs):
            rows = fixtures.family_cases("v13-" + panel, family + 1000 * salt, domain, lead, heading + "\n{flags}")
            for r in rows:
                if r["pair"] == source and r["panel"] == "same_count":
                    yield dict(r, family=family, pair=pair)


def layout(r):
    # results/v12/recount.py, which also executes the recount on import.
    def part(flag):
        return flag.split("_")[-1]
    return (tuple(sorted(map(part, r["required"]))),
            tuple((part(f), r["flags"][f]) for f in r["ordered_flags"]), r["local_key"])


def prepare(tokenizer, panel):
    # V9 checks token alignment and locates the two mapping tokens.
    domains = [frame[0] for frame in FRAMES[panel]]
    with patch.dict(atlas.SETS, {panel: (FAMILIES[panel], domains)}), \
            patch.object(atlas, "fixtures", recipients):
        return atlas.prepare(tokenizer, panel)


def templates(rows):
    leads, layouts = set(), set()
    for r in rows:
        lines = r["prompt"].splitlines()
        def strip(line):
            for item in r["flags"]:
                line = line.replace(item, " ")
            return " ".join(re.findall("[a-z]+", line.lower()))
        leads.add(strip(lines[1]))
        layouts.add(tuple(map(strip, lines[2:lines.index("---")])))
    return leads, layouts


def check():
    old = list(single.fresh(("same_count", "main", "irrelevant")))
    for name in ("map", "confirm"):
        old.extend(atlas.fixtures(name))
    seen_layouts = set(map(layout, old))
    training = list(fixtures.cases())
    seen_layouts.update(layout(r) for r in training if r["split"] == "train")
    old.extend(training)
    leads, layouts = templates(old)
    names = {r["domain"] for r in old}
    for panel, families in FAMILIES.items():
        rows = list(recipients(panel))
        current = set(map(layout, rows))
        assert seen_layouts.isdisjoint(current), (panel, seen_layouts & current)
        seen_layouts.update(current)
        patterns = Counter((tuple(r["flags"][f] for f in r["ordered_flags"]), r["state"]) for r in rows)
        correct = sum(max(patterns[bits, s] for s in atlas.STATES) for bits in {bits for bits, _ in patterns})
        assert 5 * correct <= 3 * len(rows), (panel, correct)
        new_leads, new_layouts = templates(rows)
        domains = {r["domain"] for r in rows}
        for seen, new in ((leads, new_leads), (layouts, new_layouts), (names, domains)):
            assert len(new) == len(families) and seen.isdisjoint(new), (panel, seen & new)
            seen.update(new)
        expected = set(product(families, (0, 1), atlas.LABELS, atlas.STATES))
        keys = [(r["family"], r["pair"], r["local_key"], r["state"]) for r in rows]
        assert len(keys) == len(expected) and set(keys) == expected
        for r in rows:
            assert sum(r["flags"].values()) == 2
            assert (r["state"] == "local") == all(r["flags"][f] for f in r["required"])
            assert (r["label"] == r["local_key"]) == (r["state"] == "local")
        assert Counter(r["label"] for r in rows) == {"A": len(rows)//2, "B": len(rows)//2}
