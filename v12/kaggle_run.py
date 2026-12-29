"""V12 on a free Kaggle graphics chip. Public code and invented cases only."""
import pathlib, shutil, subprocess, sys, time
COMMIT = "FILL"; START = time.time()
R = pathlib.Path("/tmp/study"); W = pathlib.Path("/kaggle/working"); go = lambda *a, **k: subprocess.run(list(map(str, a)), check=True, **k)
go("git", "clone", "-q", "https://github.com/stevenammer/routing-model-surgery", R); go("git", "-C", R, "checkout", "-q", COMMIT); go("sha256sum", "-c", "LOCKED.sha256", cwd=R / "v12")
go(sys.executable, "-m", "pip", "install", "-q", "transformers==5.2.0", "peft==0.18.1")
step = lambda *a, t=2400: go(sys.executable, "v12/copies.py", *a, cwd=R, timeout=t)
for kind in ("same", "mlp", "early"): step("check", kind, 1, f"/tmp/check-{kind}")  # any failure stops everything
for kind, start in (("same", 1), ("early", 1), ("mlp", 1), ("same", 2), ("early", 2), ("mlp", 2)):
    if time.time() - START > 9000: print("out of time before", kind, start, flush=True); break
    out = W / f"{kind}-{start}"
    try: step("train", kind, start, out); step("test", kind, start, out)
    except subprocess.SubprocessError as e: print("FAILED", kind, start, repr(e)[:300], flush=True)
    shutil.rmtree(out / "home", ignore_errors=True); print(kind, start, "minutes so far", round((time.time() - START) / 60), flush=True)
subprocess.run([sys.executable, "v12/score.py", str(W)], cwd=R)
