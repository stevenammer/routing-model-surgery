"""CPU tests. No downloads, adapters or model files."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v13 import colab_run, copies, panels, score


def fake():
    rows = []
    for b, f, p, k, s in product(score.BLOCKS, panels.FAMILIES["A"], (0, 1), "AB", panels.atlas.STATES):
        arms = dict.fromkeys(score.ARMS, -1.)
        arms["route" if b < 15 else "letter"] = 1.
        rows.append(dict(block=b, family=f, pair=p, mapping=k, state=s, base=-1.,
                         route_norm=1., letter_norm=2., arms=arms, swapped=-1.))
    return rows


def scoring():
    rows = fake()
    yes = score.read(rows)
    assert yes["usable"] and yes["onset"] == yes["handover"] == yes["v12_handover"] == 15
    copies = {name: {"A": yes, "B": yes if name.endswith("-11") else None} for name in score.COPIES}
    assert score.verdict(copies) == "YES"
    copies["mlp-11"]["B"] = None
    assert score.verdict(copies) == "CAN'T TELL"
    copies["mlp-11"]["A"] = None
    copies["mlp-12"]["B"] = yes
    copies["same-14"]["A"] = None
    assert score.verdict(copies) == "YES"
    for i, b in enumerate((14, 16)):
        other = dict(yes, onset=b)
        copies[f"early-{12+i}"] = dict(A=other, B=other)
        assert score.verdict(copies) == ("NO" if i else "CAN'T TELL")
    for bad in (rows[:-1], rows + rows[:1], [dict(rows[0], base=float("nan")), *rows[1:]]):
        try:
            score.read(bad)
        except ValueError:
            continue
        raise AssertionError("accepted invalid panel")
    for r in rows[:11]:
        r["arms"]["sham"] = 1
    assert score.read(rows)["usable"]
    rows[11]["arms"]["sham"] = 1
    assert not score.read(rows)["usable"]
    rows = fake()
    del rows[0]["swapped"]
    assert score.read(rows)["usable"]
    for r in rows[:4]:
        r["arms"]["matched_sham"] = 1
    noisy = score.read(rows)
    assert noisy["worst_matched_sham"] == 4 and not noisy["usable"]
    for r in rows:
        if r["block"] == 22:
            r["arms"]["route"] = 1
    assert score.read(rows)["handover"] is None
    for r in rows:
        if r["block"] < 23:
            r["arms"]["letter"] = -1
    late = score.read(rows)
    assert late["onset"] is None and late["unresolved"]
    assert not score.needs_b(noisy, True)
    assert score.needs_b(yes, True) and not score.needs_b(yes, False)
    assert score.needs_b(other, False)


def saved_results():
    def train(kind, start, out):
        adapter = out / "adapter"
        adapter.mkdir(parents=True)
        (adapter / "adapter_model.safetensors").write_bytes(b"weights")
        (adapter / "adapter_config.json").write_bytes(b"config")
        who = dict(kind=kind, start=start, seed=20261229 + 1000 * start,
                   config_sha256=score.digest(b"config"), weights_sha256=score.digest(b"weights"))
        copies.publish(out / "identity.json", who)
        copies.publish(out / "competence-receipt.json", dict(seed=who["seed"], gpu="cpu",
                       model=score.atlas.MODEL, revision=score.atlas.REVISION, adapter_sha256=who["weights_sha256"]))

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        name = "same-11"
        out = root / name
        with patch.object(copies.training, "train", train):
            who = copies.train("same", 11, out)
        rows = fake()
        for letter in ("A", "B"):
            data = dict(panel=letter, model=score.atlas.MODEL, revision=score.atlas.REVISION,
                        adapter_sha256=who["weights_sha256"], rows=rows, rows_sha256=score.rows_hash(rows))
            data["fingerprint"] = score.fingerprint(data, who)
            copies.publish(out / f"panel-{letter}.json", data)
            for r in rows:
                r["family"] += 20
        colab_run.record_failure(out, "B", "test failure")
        with redirect_stdout(StringIO()):
            pair = score.main(root)[name]
        assert pair["A"]["usable"] and pair["B"] is None
        colab_run.clear_failure(out, "B")
        (out / "panel-A.json").write_text("{")
        with redirect_stdout(StringIO()):
            pair = score.main(root)[name]
        assert pair["A"] is None and pair["B"]["usable"]
        with patch.object(score.atlas, "REVISION", "changed"), redirect_stdout(StringIO()) as report:
            score.main(root)
        assert "WITHHELD" in report.getvalue()
        (out / "adapter/adapter_config.json").write_bytes(b"changed")
        with redirect_stdout(StringIO()) as report:
            score.main(root)
        assert "WITHHELD" in report.getvalue()
        with patch.object(Path, "read_bytes", side_effect=[b"bad", b"bad", b"ok"]) as reads:
            copies.publish_bytes(root / "retry", b"ok")
            assert reads.call_count == 3


def scheduling():
    calls = []
    def scan(folder, name, letter, **options):
        calls.append((name, letter))
        return dict(usable=True, onset=16)

    with patch.object(colab_run, "adapter"), patch.object(colab_run, "panel", scan):
        colab_run.run(Path("."), 100, 10)
    assert calls[:12] == [(n, "A") for n in score.COPIES]
    assert calls[12:] == [(n, "B") for n in score.COPIES]
    with TemporaryDirectory() as tmp, patch.object(colab_run, "monotonic", return_value=91), \
            patch.object(colab_run, "step") as step:
        assert colab_run.panel(Path(tmp), "same-12", "B", deadline=100, estimate=10) is None
        step.assert_not_called()


def tiny():
    import torch
    from transformers import Qwen3_5Config, Qwen3_5ForConditionalGeneration
    from v13.scan import measure

    torch.manual_seed(13)
    torch.set_num_threads(1)
    config = Qwen3_5Config(text_config=dict(
        vocab_size=32, hidden_size=16, intermediate_size=16, num_hidden_layers=24,
        num_attention_heads=1, num_key_value_heads=1, head_dim=16, linear_key_head_dim=8,
        linear_value_head_dim=8, linear_num_key_heads=1, linear_num_value_heads=1,
        pad_token_id=0, rope_parameters={"rope_type": "default", "mrope_section": [1, 1, 0],
                                        "partial_rotary_factor": .25, "rope_theta": 10000.}),
        vision_config=dict(depth=1, hidden_size=16, intermediate_size=16, num_heads=1, out_hidden_size=16))
    model = Qwen3_5ForConditionalGeneration(config).eval()
    layers = model.model.language_model.layers
    data = {(740, p): ([[1, p+2, i%2+4, i//2+6, 7-i//2, 8] for i in range(4)],
                       {"rule": [3, 4], "final": [5]}) for p in (0, 1)}
    rows = measure(model, layers, [9, 10], data, data)
    assert len(rows) == 192 and {r["block"] for r in rows} == set(score.BLOCKS)
    assert all(set(r["arms"]) == set(score.ARMS) for r in rows)
    assert all(not layer._forward_hooks for layer in layers)
    assert all(any(r["arms"]["letter"] != r["base"] for r in rows if r["block"] == b)
               for b in score.BLOCKS)
    print("CPU hooks passed on all 24 blocks")


if __name__ == "__main__":
    panels.check()
    scoring()
    with redirect_stdout(StringIO()):
        saved_results()
        scheduling()
    print("panels, scoring, receipts and scheduling passed")
    try:
        import torch, transformers
    except ImportError as exc:
        print("CPU hooks skipped:", exc)
    else:
        try:
            tok = transformers.AutoTokenizer.from_pretrained(panels.atlas.MODEL,
                  revision=panels.atlas.REVISION, local_files_only=True, trust_remote_code=False)
        except OSError as exc:
            print("cached tokenizer skipped:", exc)
        else:
            for panel, families in panels.FAMILIES.items():
                assert len(panels.prepare(tok, panel)) == 2 * len(families)
            print("cached tokenizer alignment passed on A, B and D")
        tiny()
