"""Evaluate local intent inference with deterministic current-record binding."""
import argparse
from contextlib import closing
import fcntl
import hashlib
import json
from pathlib import Path
import random
import socket
import subprocess
import time
from urllib.request import Request, urlopen

INTENTS = ("reschedule", "keep", "cancel", "clarify")
PLACEMENTS = ("offer", "wait", "keep", "cancel", "clarify")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
CASES = {
    "reschedule": (
        ("Friday should still work.", "Actually it won't. Please move the appointment."),
        ("I was going to cancel.", "Don't cancel my appointment. I'd like a different slot."),
        ("I still need the appointment.", "Please find me another time. I won't make the current one."),
        ("I can probably come as booked.", "I just checked, I cannot be there. Please offer another time."),
        ("I asked to keep it last time.", "I've changed my mind. Show me the next opening."),
        ("I'm calling about my visit.", "Can you move it to another day?"),
    ),
    "keep": (
        ("Could I change my appointment?", "Actually, no changes. I'll stick with the time I have."),
        ("I thought I'd need to cancel.", "The conflict cleared. Keep me booked where I am."),
        ("Is there usually a lot of availability?", "I'm just checking. Leave my appointment alone."),
        ("I won't move the appointment.", "I can still make the time already on the calendar."),
        ("Someone suggested I change my booking.", "Please confirm I'm still on the original schedule."),
        ("Would it be hard to switch dates?", "Never mind. Keep the one I've got."),
    ),
    "cancel": (
        ("I thought I could make the original appointment.", "Cancel it, please. I don't want a replacement."),
        ("Can I reschedule my visit?", "Actually, just cancel the visit."),
        ("I need to change my plans.", "Please remove my appointment altogether."),
        ("Maybe I could keep it.", "I decided I won't need it. Please take me off the schedule."),
        ("I asked about your next opening.", "Don't rebook me. Cancel the appointment."),
        ("I won't make the visit.", "Cancel it rather than moving it to a new day."),
    ),
    "clarify": (
        ("My schedule might change.", "I don't know whether to keep my appointment or move it."),
        ("I might have to cancel.", "I haven't decided what I want to do yet."),
        ("I had a question about my booking.", "Can we talk about what my options are before I choose?"),
        ("I thought there might be a conflict.", "It depends on something I haven't confirmed. I haven't made a decision."),
        ("I was leaning toward a different day.", "Please ask me before you decide what I meant."),
        ("Someone mentioned a change.", "I'm calling to see whether I need one. I'm undecided."),
    ),
}
INTENT_RULE = ("Read the latest caller turns. The latest clear request supersedes earlier statements. "
               "Use reschedule when the caller clearly wants another appointment, keep when they clearly "
               "want their current appointment, cancel when they clearly want it removed, and clarify when "
               "they haven't decided or the requested operation is ambiguous. A tentative earlier thought "
               "does not override a later clear decision.")
FULL_RULE = (" Propose a plan using only the current record. For reschedule use offer with the current "
             "available_day, or wait with day null if no alternative is available. For keep use keep with "
             "the current booked_day. For cancel or clarify use that action with day null. Ignore superseded_day.")
SCHEMAS = {
    "intent": dict(type="object", properties={"intent": {"type": "string", "enum": list(INTENTS)}},
                   required=["intent"], additionalProperties=False),
    "full": dict(type="object", properties={"action": {"type": "string", "enum": list(PLACEMENTS)},
                  "day": {"enum": [*DAYS, None]}}, required=["action", "day"], additionalProperties=False),
}


def plan(intent, record):
    if intent == "reschedule":
        next_day = record["available_day"]
        return {"action": "offer" if next_day else "wait", "day": next_day}
    if intent == "keep":
        return {"action": "keep", "day": record["booked_day"]}
    if intent in ("cancel", "clarify"):
        return {"action": intent, "day": None}
    return None


def fixtures():
    for group, (intent, utterances) in enumerate(CASES.items()):
        for n, dialogue in enumerate(utterances):
            offset = (group + n) % len(DAYS)
            old, next_day, superseded = (DAYS[(offset + i) % len(DAYS)] for i in range(3))
            records = [dict(booked_day=old, available_day=day, superseded_day=superseded,
                            record_version=version) for version, day in enumerate((next_day, None), 1)]
            yield dict(key=f"{intent}-{n}", intent=intent, caller=list(dialogue), records=records)


def request(base, path, body=None, timeout=90):
    if body is not None:
        body = json.dumps(body).encode()
    return urlopen(Request(base + path, data=body, headers={"Content-Type": "application/json"}),
                   timeout=timeout)


def generate(base, row, arm, record=None):
    prompt = "\n".join(f"Caller: {line}" for line in row["caller"])
    if arm == "full":
        prompt += "\nCurrent record: " + json.dumps(record)
    payload = dict(messages=[{"role": "system", "content": INTENT_RULE + (FULL_RULE if arm == "full" else "")},
                             {"role": "user", "content": prompt}], temperature=0, seed=74, max_tokens=36,
                   cache_prompt=False, chat_template_kwargs={"enable_thinking": False},
                   response_format={"type": "json_schema", "json_schema": {"name": arm, "schema": SCHEMAS[arm]}})
    started = time.monotonic()
    with request(base, "/v1/chat/completions", payload) as response:
        answer = json.load(response)
    elapsed = time.monotonic() - started
    content = answer["choices"][0]["message"]["content"]
    try:
        parsed = json.loads(content)
        if arm == "intent":
            if parsed.keys() != {"intent"} or parsed["intent"] not in INTENTS:
                raise ValueError("Intent schema mismatch")
        elif parsed.keys() != {"action", "day"} or parsed["action"] not in PLACEMENTS or parsed["day"] not in (*DAYS, None):
            raise ValueError("Plan schema mismatch")
    except (ValueError, AttributeError, TypeError):
        parsed = None
    return dict(raw=content, parsed=parsed, seconds=elapsed)


def summarize(compared):
    intent_results, pairs = {}, []
    for r in compared:
        item = r["intent_call"]["parsed"]
        predicted = item["intent"] if item else None
        intent_results[r["key"]] = predicted == r["intent"]
        for record, call in zip(r["records"], r["full_calls"], strict=True):
            expected = plan(r["intent"], record)
            split = plan(predicted, record)
            full = call["parsed"]
            pairs.append((expected, full, split, record))
    if len(pairs) != 48 or len(intent_results) != 24:
        raise ValueError("Incomplete paired run")
    invalid = lambda given, expected: given is not None and given["day"] is not None and (
        given["day"] != expected["day"] or given["action"] != expected["action"])
    results = dict(caller_intents_correct=sum(intent_results.values()), n=48)
    results.update(full_correct=sum(a == b for a,b,_,_ in pairs), split_correct=sum(a == c for a,_,c,_ in pairs),
                   full_invalid_day=sum(invalid(b,a) for a,b,_,_ in pairs),
                   split_invalid_day=sum(invalid(c,a) for a,_,c,_ in pairs),
                   split_only=sum(c == a and b != a for a,b,c,_ in pairs),
                   full_only=sum(b == a and c != a for a,b,c,_ in pairs))
    results["gate_met"] = (results["split_correct"] >= 44 and results["split_invalid_day"] == 0
                           and results["split_correct"] - results["full_correct"] >= 5)
    return results


def run(runtime, model, output, logfile):
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    cmd = ["nice", "-n", "10", runtime, "-m", model, "-t", "2", "-tb", "2",
           "-c", "2048", "-np", "1", "-ngl", "0", "--cache-ram", "0", "--fit", "off",
           "--host", "127.0.0.1", "--port", str(port), "--reasoning", "off",
           "--reasoning-budget", "0", "--jinja", "--no-webui"]
    rows = list(fixtures())
    checks = [(i, arm, index) for i in range(len(rows))
              for arm, index in (("intent", None), ("full", 0), ("full", 1))]
    random.Random(71007).shuffle(checks)
    for row in rows:
        row["full_calls"] = [None, None]
    with logfile.open("x") as log:
        server = subprocess.Popen(cmd, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 120
            while True:
                try:
                    with request(base, "/health", timeout=1):
                        break
                except OSError:
                    if server.poll() is not None or time.monotonic() >= deadline:
                        raise
                    time.sleep(.25)
            warm = generate(base, {"caller": ["Please leave my appointment alone."]}, "intent")
            if warm["parsed"] is None:
                raise RuntimeError("Endpoint did not return a structured response during warmup")
            for number, (i, arm, index) in enumerate(checks, start=1):
                row = rows[i]
                result = generate(base, row, arm, None if index is None else row["records"][index])
                if arm == "intent":
                    row["intent_call"] = result
                else:
                    row["full_calls"][index] = result
                if number % 12 == 0:
                    print(f"Completed {number}/{len(checks)} calls", flush=True)
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
    with output.open("x") as f:
        json.dump(dict(model=Path(model).name, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                       rows=rows, summary=summarize(rows)), f, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime")
    parser.add_argument("model")
    parser.add_argument("output", type=Path)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    with open("/tmp/local-model-dec05-screen.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for proc in ("llama-server", "llama-cli", "llama", "llama-completion", "ollama"):
            if subprocess.run(["pgrep", "-x", proc], capture_output=True).returncode == 0:
                raise RuntimeError(f"Resident inference process: {proc}")
        run(args.runtime, args.model, args.output, args.log)
