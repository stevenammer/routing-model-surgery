"""V12: train one new copy, or run V11's final-token test on it. Usage: copies.py check|train|test KIND START OUT"""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))

SAME = "['q_proj', 'v_proj']"
KINDS = {"same": (SAME, 12),
         "mlp": ("r'.*language_model\\.layers\\.\\d+\\.mlp\\.(up|down)_proj'", 48),
         "early": ("r'.*language_model\\.layers\\.(\\d|1[01])\\.mlp\\.(up|down)_proj'", 24)}
COMPETENCE = "0e3532c43fbfe90daf41641c489e7200de3f41d098914902dcd2540bdbf30a96"  # sha256 of v2/competence.py, filled in when locked
BLOCKS = range(6, 24)


def trainer(kind, start):
    """V2's own training code with the place it writes, the matching count check and the random start changed."""
    raw = (ROOT / "v2/competence.py").read_bytes(); assert hashlib.sha256(raw).hexdigest() == COMPETENCE, "training code changed"
    text = raw.decode(); target, count = KINDS[kind]
    for old, new in (("target_modules=" + SAME, "target_modules=" + target), ("len(b_factors) != 12", f"len(b_factors) != {count}"), ("SEED = 20261202", f"SEED = {20261229 + 1000 * start}")):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    space = {"__name__": "competence_v12"}; exec(compile(text, "v2/competence.py", "exec"), space); return space["run"]


def data():
    from v2.fixtures import freeze
    manifest = json.loads((ROOT / "v2/manifest.json").read_text()); folder = Path("/tmp/v12-data"); assert freeze(folder) == manifest, "training cases changed"; return folder, manifest


def test(kind, start, out, **options):
    from v11 import single
    adapter = out / "adapter"; home = out / "home"; link = home / "results/v2/qualification/adapter"; link.parent.mkdir(parents=True, exist_ok=True)
    if not link.exists(): link.symlink_to(adapter.resolve())
    digest = lambda f: hashlib.sha256((adapter / f).read_bytes()).hexdigest()
    who = json.loads((out / "identity.json").read_text()); assert (who["kind"], who["start"]) == (kind, start), "wrong copy"
    assert link.resolve() == adapter.resolve() and digest("adapter_model.safetensors") == who["weights_sha256"] and digest("adapter_config.json") == who["config_sha256"], "copy changed since training"
    single.ROOT, single.ADAPTER_SHA256, single.ADAPTER_CONFIG_SHA256, single.BLOCKS = home, who["weights_sha256"], who["config_sha256"], BLOCKS
    single.main(str(out / "final-token.json"), **options)


def train(kind, start, out):
    result = trainer(kind, start)(*data(), out); sha = lambda f: hashlib.sha256((out / "adapter" / f).read_bytes()).hexdigest()
    config = json.loads((out / "adapter/adapter_config.json").read_text()); assert (config["r"], config["lora_alpha"]) == (8, 16) and result["seed"] == 20261229 + 1000 * start and result["adapter_sha256"] == sha("adapter_model.safetensors")
    (out / "identity.json").write_text(json.dumps(dict(kind=kind, start=start, seed=result["seed"], targets=config["target_modules"], weights_sha256=result["adapter_sha256"], config_sha256=sha("adapter_config.json")), indent=1)); return result["adapted"]


if __name__ == "__main__":
    step, kind, start, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True)
    if step == "check":
        result = trainer(kind, start)(*data(), out, canary=True); print(kind, json.dumps(result), flush=True)
        if not result["passed"]: sys.exit("training check failed")
    elif step == "train": print(kind, start, json.dumps(train(kind, start, out)), flush=True)
    elif step == "test": test(kind, start, out)
    else: sys.exit("unknown step " + step)
