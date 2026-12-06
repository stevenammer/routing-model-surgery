"""Replay late appointment mutations through synthetic prerendered voice."""
import argparse
import ctypes as c
import hashlib
import io
import itertools
import json
from pathlib import Path
import random
from statistics import median
import tempfile
from time import perf_counter_ns
import wave

from v7.bind import plan

POLICIES = ("unconditional", "validated_cache", "validated_reactive")
SCRIPT = {
    ("offer", "Tuesday"): "Tuesday is available.",
    ("offer", "Wednesday"): "Wednesday is available.",
    ("offer", "Thursday"): "Thursday is available.",
    ("wait", None): "There are no open appointments right now.",
    ("keep", "Monday"): "Your Monday appointment is still on the calendar.",
}
CACHED = set(SCRIPT) - {("offer", "Thursday")}


def calendar(version, available):
    return dict(record_version=version, booked_day="Monday", available_day=available)


def fixtures():
    # Expected lines are set independently of the binding implementation.
    definitions = (
        ("unchanged", 1, 1, "reschedule", "Tuesday", "Tuesday is available.", None),
        ("changed_date", 1, 2, "reschedule", "Wednesday", "Wednesday is available.", None),
        ("withdrawal", 1, 2, "reschedule", None, "There are no open appointments right now.", None),
        ("restored_after_withdrawal", 1, 3, "reschedule", "Tuesday", "Tuesday is available.", None),
        ("caller_reversal", 2, 1, "keep", "Tuesday", "Your Monday appointment is still on the calendar.", None),
        ("novel_date", 1, 2, "reschedule", "Thursday", "Thursday is available.", None),
        ("resume_before_selection", 2, 1, None, "Tuesday", None, None),
        ("update_before_publication", 1, 1, "reschedule", "Tuesday", None, "record"),
        ("resume_before_publication", 1, 1, "reschedule", "Tuesday", None, "turn"),
    )
    return [dict(name=name, turn=turn, record=calendar(ver, available), intent=intent,
                 expected=expected, last_change=change)
            for name, turn, ver, intent, available, expected, change in definitions]


class Flite:
    def __init__(self, temp):
        self.temp = temp
        self.flite = c.CDLL("libflite.so.1", mode=c.RTLD_GLOBAL)
        self.flite.flite_init()
        self.flite.flite_text_to_speech.argtypes = [c.c_char_p, c.c_void_p, c.c_char_p]
        self.flite.flite_text_to_speech.restype = c.c_float
        self.library = c.CDLL("libflite_cmu_us_slt.so.1")
        register = self.library.register_cmu_us_slt
        register.argtypes = [c.c_char_p]
        register.restype = c.c_void_p
        self.voice = register(None)

    def render(self, line):
        wav = self.temp / "output.wav"
        duration = self.flite.flite_text_to_speech(line.encode(), self.voice, bytes(wav))
        if duration <= 0:
            raise RuntimeError("Flite failed to render speech")
        return wav.read_bytes()


def select(case, policy, bank, renderer):
    early = ("offer", "Tuesday")
    scheduled_rev = (case["turn"], case["record"]["record_version"])
    if policy == "unconditional":
        return SCRIPT[early], bank[early], "early_hit"
    intent = case["intent"]
    if intent is None:
        return None, None, "suppressed_before_selection"
    output = plan(intent, case["record"])
    key = (output["action"], output["day"])
    line = SCRIPT[key]
    cached = policy == "validated_cache" and key in bank
    data = bank[key] if cached else renderer.render(line)
    # A deterministic event is injected at the last point before publishing.
    turn, record = scheduled_rev
    receipt = (turn + int(case["last_change"] == "turn"), record + int(case["last_change"] == "record"))
    if receipt != scheduled_rev:
        return None, None, "suppressed_before_publication"
    return line, data, "hit" if cached else "rendered"


def percentile95(values):
    ordered = sorted(values)
    return ordered[(95 * len(values) + 99) // 100 - 1]


def summarize(rows):
    expected = {(repetition, case["name"], policy)
                for repetition, case, policy in itertools.product(range(8), fixtures(), POLICIES)}
    observed = {(r["repetition"], r["case"], r["policy"]) for r in rows}
    if observed != expected or len(rows) != len(expected):
        raise ValueError("Incomplete replay")
    result = {}
    for policy in POLICIES:
        cohort = [r for r in rows if r["policy"] == policy]
        result[policy] = dict(
            total=len(cohort), correct=sum(r["correct"] for r in cohort),
            required_suppressions=sum(r["expected"] is None for r in cohort),
            suppressions_correct=sum(r["correct"] and r["expected"] is None for r in cohort),
        )
    hits = {(r["case"], r["repetition"]) for r in rows
            if r["policy"] == "validated_cache" and r["status"] == "hit" and r["correct"]}
    misses = {(r["case"], r["repetition"]) for r in rows if r["policy"] == "validated_cache"
              and r["status"] == "rendered" and r["correct"]}
    for name, cases in (("matched_hits", hits), ("forced_misses", misses)):
        result[name] = {}
        for policy in POLICIES[1:]:
            times = [r["ready_ns"] for r in rows if (r["case"], r["repetition"]) in cases
                     and r["policy"] == policy and r["correct"]]
            result[name][policy] = dict(
                n=len(times), p50_ns=median(times) if times else None,
                p95_ns=percentile95(times) if times else None
            )
    return result


def main(output):
    with tempfile.TemporaryDirectory() as temp:
        renderer = Flite(Path(temp))
        warm = {line: renderer.render(line) for line in SCRIPT.values()}
        bank = {key: renderer.render(SCRIPT[key]) for key in CACHED}
        oracle = {SCRIPT[key]: hashlib.sha256(wav).hexdigest() for key, wav in bank.items()}
        repeatable_startup = {SCRIPT[key]: bank[key] == warm[SCRIPT[key]] for key in bank}
        audio_checks = {}
        for key, audio in bank.items():
            with wave.open(io.BytesIO(audio)) as wav:
                assert wav.getnframes() > 0 and wav.getnchannels() == 1
                audio_checks[SCRIPT[key]] = [wav.getframerate(), wav.getnframes()]
        rows = []
        blocks = list(itertools.product(range(8), enumerate(fixtures())))
        random.Random(81005).shuffle(blocks)
        orders = list(itertools.permutations(POLICIES))
        for repetition, (index, case) in blocks:
            for policy in orders[(repetition + index) % len(orders)]:
                start = perf_counter_ns()
                line, wav, status = select(case, policy, bank, renderer)
                elapsed = perf_counter_ns() - start
                sha = hashlib.sha256(wav).hexdigest() if wav is not None else None
                if wav is None:
                    valid_audio = line is None
                else:
                    with wave.open(io.BytesIO(wav)) as readable:
                        valid_audio = readable.getnframes() > 0 and readable.getnchannels() == 1
                    if status in ("hit", "early_hit"):
                        valid_audio = valid_audio and sha == oracle.get(case["expected"])
                rows.append(dict(case=case["name"], repetition=repetition, policy=policy, expected=case["expected"],
                                 line=line, wave_sha256=sha, status=status, ready_ns=elapsed,
                                 correct=(line == case["expected"] and valid_audio)))
    with output.open("x") as file:
        json.dump(dict(fixture=fixtures(), audio=audio_checks, waveform_oracle=oracle, startup_pcm_repeatable=repeatable_startup,
                       rows=rows, summary=summarize(rows)), file, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
