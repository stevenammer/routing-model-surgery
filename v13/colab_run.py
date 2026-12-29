"""Run from a checked-out repo with one GPU: python v13/colab_run.py DRIVE_FOLDER."""
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from tempfile import TemporaryDirectory
from importlib.metadata import PackageNotFoundError, version

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v13 import copies, score


def step(*args):
    subprocess.run([sys.executable, str(Path(copies.__file__)), *map(str, args)], check=True)


def check(folder, kind, chip):
    out = folder / "checks" / kind
    path = out / "canary-receipt.json"

    def valid():
        receipt = json.loads(path.read_text())
        score.verify(receipt, receipt)
        return (receipt["kind"], receipt["start"], receipt["gpu"], receipt["steps"], receipt["passed"]) == (
            kind, 11, chip, 12, True)

    try:
        if valid():
            return
    except score.INVALID:
        pass
    step("check", kind, 11, out)
    if not valid():
        raise ValueError(f"{kind} training check failed")


def record_failure(out, stage, exc):
    print(out.name, "FAILED", stage, exc, flush=True)
    failed = score.failures(out)
    failed[stage] = str(exc)
    copies.publish(out / "FAILED", failed)


def clear_failure(out, stage):
    failed = score.failures(out)
    if stage in failed:
        del failed[stage]
        copies.publish(out / "FAILED", failed)


def adapter(folder, name):
    out = folder / name
    if not (out / "identity.json").exists():
        step("train", *name.split("-"), out)
    receipt = score.identity(out, name)
    clear_failure(out, "train")
    return receipt


def panel(folder, name, letter, *, chip=None, deadline=None, estimate=None):
    out = folder / name
    if letter not in score.failures(out):
        try:
            result = score.load(out, name, letter)
            if chip is None or json.loads((out / f"panel-{letter}.json").read_text())["gpu"] == chip:
                return result
        except score.Conflict:
            raise
        except score.INVALID:
            pass
    if deadline is not None and monotonic() + estimate > deadline:
        print(name, letter, "deferred by nine-hour session limit", flush=True)
        return None
    step("test", *name.split("-"), letter, out)
    result = score.load(out, name, letter)
    clear_failure(out, letter)
    return result


def canary(folder, overhead, chip):
    name = "same-11"
    out = folder / name
    stage = "train"
    try:
        receipt = adapter(folder, name)
        if receipt["gpu"] != chip:
            # Time a disposable training run. Keep the original voting copy.
            with TemporaryDirectory(dir="/tmp") as tmp:
                step("train", "same", 11, Path(tmp) / name)
                receipt = score.identity(Path(tmp) / name, name)
        stage = "D"
        controls = panel(folder, name, "D", chip=chip)
        timing = json.loads((out / "panel-D.json").read_text())
        if timing["gpu"] != chip or receipt["gpu"] != chip:
            raise ValueError("timing chip mismatch")
    except Exception as exc:
        record_failure(out, stage, exc)
        raise
    print("D control maxima", {a: controls["worst_" + a] for a in score.CONTROLS}, flush=True)
    seconds = timing["seconds"]
    total = overhead + 12 * receipt["seconds"] + (1 + 2 * (12 + 6)) * seconds
    print("train seconds", receipt["seconds"], "D seconds", seconds, "projected hours", total / 3600, flush=True)
    if not 0 < total <= 8 * 3600:
        sys.exit("stopped at eight-hour budget check")
    return 2 * seconds


def run(folder, deadline, estimate):
    selected = set()
    planned, extra = [], []
    for name in score.COPIES:
        kind = name.split("-")[0]
        stage = "train"
        try:
            adapter(folder, name)
            stage = "A"
            a = panel(folder, name, "A")
            first = kind not in selected
            if score.needs_b(a, first):
                (planned if first else extra).append(name)
            if a["usable"]:
                selected.add(kind)
        except Exception as exc:
            record_failure(folder / name, stage, exc)

    for name in planned + extra:
        try:
            panel(folder, name, "B", deadline=deadline if name in extra else None, estimate=estimate)
        except Exception as exc:
            record_failure(folder / name, "B", exc)


def versions():
    for package, expected in (("transformers", "5.2.0"), ("peft", "0.18.1")):
        try:
            installed = version(package)
        except PackageNotFoundError:
            installed = "missing"
        if installed != expected:
            sys.exit(f"requires {package}=={expected}, found {installed}")


def main(folder):
    versions()
    import torch
    assert torch.cuda.is_available(), "one GPU required"
    chip = torch.cuda.get_device_name()
    print(chip, flush=True)
    started = monotonic()
    folder.mkdir(parents=True, exist_ok=True)
    for kind in score.KINDS:
        check(folder, kind, chip)
    estimate = canary(folder, monotonic() - started, chip)
    run(folder, started + 9 * 3600, estimate)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
