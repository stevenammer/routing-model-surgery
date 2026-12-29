"""Tell a small model which choices fail, or stop it from picking them? Invented cases only."""
import concurrent.futures as cf, glob, hashlib, json, os, random, re, subprocess, threading, time, urllib.request
OUT = "/kaggle/working/"
MODELS = json.loads('[{"name": "qwen35-4b", "prefill": false, "url": "https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf", "sha": "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4"}, {"name": "lfm25-8b", "prefill": true, "url": "https://huggingface.co/LiquidAI/LFM2.5-8B-A1B-GGUF/resolve/main/LFM2.5-8B-A1B-Q4_0.gguf", "sha": "48ed1465d761311b2fd57b7fb46cf969a20b3a8281945b04e10f52bd1609e715"}]')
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
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while (b := f.read(1 << 24)): h.update(b)
    return h.hexdigest()
def main():
    os.makedirs("/tmp/pb", exist_ok=True); print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True, capture_output=True, text=True).stdout, flush=True)
    rel = json.load(urllib.request.urlopen("https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b13762"))
    for u in [a["browser_download_url"] for a in rel["assets"] if "ubuntu-cuda-12.8-x64" in a["name"]]: subprocess.run(f"cd /tmp/pb && curl -sSfL -O '{u}' && tar xzf '{u.split('/')[-1]}'", shell=True, check=True)
    exe = glob.glob("/tmp/pb/**/llama-server", recursive=True)[0]
    own = ":".join(sorted({os.path.dirname(x) for x in glob.glob("/tmp/pb/**/*.so*", recursive=True)})); sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.split()
    drivers = list(dict.fromkeys(os.path.dirname(x) for x in sh("find / -name 'libcuda.so.1' -not -path '/proc/*' -not -path '*/stubs/*' 2>/dev/null"))); print("driver folders", drivers, flush=True)
    for d in [*sorted(drivers, key=lambda d: "nvidia" not in d), None]:  # one driver copy at a time; a mix of two fails
        libs = f"{d}:{own}" if d else own
        seen = subprocess.run([exe, "--list-devices"], env=dict(os.environ, LD_LIBRARY_PATH=libs), capture_output=True, text=True); print(d, seen.stdout[-300:], seen.stderr[-200:], flush=True)
        if "CUDA0" in seen.stdout + seen.stderr: break
    else: raise SystemExit("no graphics chip seen, stopping")
    chips = subprocess.run("nvidia-smi -L | wc -l", shell=True, capture_output=True, text=True).stdout.strip(); C = make()
    def one(n, m):
        path = f"/tmp/{m['name']}.gguf"; urllib.request.urlretrieve(m["url"], path); assert sha(path) == m["sha"], "not the same model file"
        port = 8090 + n; env = dict(os.environ, LD_LIBRARY_PATH=libs, CUDA_VISIBLE_DEVICES=str(n % int(chips)))
        srv = subprocess.Popen([exe, "-m", path, "--port", str(port), "-c", "16384", "-np", "4", "-ngl", "99", "--jinja", "-t", "2"], env=env, stdout=open(f"/tmp/{m['name']}.log", "w"), stderr=subprocess.STDOUT)
        for _ in range(300):
            try: urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2); break
            except Exception:
                if srv.poll() is not None: raise SystemExit(open(f"/tmp/{m['name']}.log").read()[-1500:])
                time.sleep(1)
        def ask(j):
            c, way, (text, allowed) = j; M = [{"role": "system", "content": ASK}, {"role": "user", "content": text}] + ([{"role": "assistant", "content": "<think>\n</think>\n"}] if m["prefill"] else [])
            body = {"messages": M, "temperature": 0, "max_tokens": 3, "grammar": f"root ::= [{allowed}]", **({} if m["prefill"] else {"chat_template_kwargs": {"enable_thinking": False}})}
            for t in range(4):
                try: d = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=300)); a = re.sub(r"<think>.*?</think>", "", d["choices"][0]["message"]["content"] or "", flags=re.S).strip(); assert a in allowed and len(a) == 1, repr(a); return {"n": c["n"], "way": way, "a": a}
                except Exception as e: bad = e; time.sleep(1)
            raise bad
        jobs = [(c, w, f(c)) for c in C for w, f in WAYS.items() if f(c)]; began = time.time()
        with cf.ThreadPoolExecutor(4) as pool: R = list(pool.map(ask, jobs))
        with open(OUT + f"choices-{m['name']}.jsonl", "w") as f: f.writelines(json.dumps(r) + "\n" for r in R)
        print(m["name"], len(R), "answers", round(time.time() - began), "s", flush=True); srv.terminate()
    with cf.ThreadPoolExecutor(2) as pool: [f.result() for f in [pool.submit(one, n, m) for n, m in enumerate(MODELS)]]
    print("finished", flush=True)
if __name__ == "__main__": main()
