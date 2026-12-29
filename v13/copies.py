"""Run check KIND START OUT, train KIND START OUT or test KIND START PANEL OUT."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v12 import copies as training
from v13 import panels, scan, score


def publish_bytes(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    expected = score.digest(payload)
    for attempt in range(3):
        try:
            with TemporaryDirectory(dir=path.parent) as tmp:
                staged = Path(tmp) / path.name
                staged.write_bytes(payload)
                staged.replace(path)
            if score.digest(path.read_bytes()) != expected:
                raise OSError(f"read-back hash mismatch: {path}")
            return
        except OSError:
            if attempt == 2:
                raise


def publish(path, data):
    publish_bytes(path, json.dumps(data, allow_nan=False).encode())


def train(kind, start, out):
    name = f"{kind}-{start}"
    if (out / "identity.json").exists():
        return score.identity(out, name)
    started = monotonic()
    with TemporaryDirectory(dir="/tmp") as tmp:
        staged = Path(tmp) / name
        training.train(kind, start, staged)
        who = json.loads((staged / "identity.json").read_text())
        receipt = json.loads((staged / "competence-receipt.json").read_text())
        who.update(model=receipt["model"], revision=receipt["revision"], gpu=receipt["gpu"],
                   seconds=monotonic() - started)
        who["fingerprint"] = score.fingerprint(who, who)
        receipt["fingerprint"] = score.fingerprint(receipt, who)
        for path in (staged / "adapter").rglob("*"):
            if path.is_file():
                publish_bytes(out / path.relative_to(staged), path.read_bytes())
        publish(out / "competence-receipt.json", receipt)
        publish(out / "identity.json", who)
    return score.identity(out, name)


def test(kind, start, panel, out):
    import torch
    from peft import PeftModel
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration
    from v9 import atlas

    started = monotonic()
    who = score.identity(out, f"{kind}-{start}")
    panels.check()
    tok = AutoTokenizer.from_pretrained(atlas.MODEL, revision=atlas.REVISION, trust_remote_code=False)
    ids = [tok.encode(" " + key, add_special_tokens=False) for key in atlas.LABELS]
    if any(len(x) != 1 for x in ids) or ids[0] == ids[1]:
        raise ValueError("expected distinct single-token letters")
    train_set = atlas.prepare(tok, "map")
    test_set = panels.prepare(tok, panel)
    torch.backends.cuda.matmul.allow_tf32 = False
    base = Qwen3_5ForConditionalGeneration.from_pretrained(
        atlas.MODEL, revision=atlas.REVISION, dtype=torch.float32, use_safetensors=True).eval().to("cuda")
    model = PeftModel.from_pretrained(base, out / "adapter", is_trainable=False).eval()
    rows = scan.measure(model, base.model.language_model.layers, [x[0] for x in ids], train_set, test_set)
    result = score.read(rows, panel)
    print({a: result["worst_" + a] for a in score.CONTROLS}, flush=True)
    data = dict(panel=panel, adapter_sha256=who["weights_sha256"], model=atlas.MODEL,
                revision=atlas.REVISION, gpu=torch.cuda.get_device_name(), seconds=monotonic()-started,
                rows_sha256=score.rows_hash(rows), rows=rows)
    data["fingerprint"] = score.fingerprint(data, who)
    publish(out / f"panel-{panel}.json", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["check", "train", "test"])
    parser.add_argument("kind", choices=score.KINDS)
    parser.add_argument("start", type=int, choices=score.STARTS)
    parser.add_argument("panel", nargs="?", choices=panels.FAMILIES)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if (args.step == "test") != bool(args.panel):
        parser.error("only test takes a panel")
    kind, start, out = args.kind, args.start, args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.step == "check":
        with TemporaryDirectory(dir="/tmp") as tmp:
            result = training.trainer(kind, start)(*training.data(), Path(tmp), canary=True)
        out.mkdir(exist_ok=True)
        result.update(kind=kind, start=start, model=panels.atlas.MODEL)
        result["fingerprint"] = score.fingerprint(result, result)
        publish(out / "canary-receipt.json", result)
        if not result["passed"]:
            sys.exit("training check failed")
    elif args.step == "train":
        print(train(kind, start, out), flush=True)
    else:
        test(kind, start, args.panel, out)


if __name__ == "__main__":
    main()
