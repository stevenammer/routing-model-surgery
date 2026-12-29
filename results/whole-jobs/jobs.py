"""30 invented jobs with answers code can check: 18 about a file, 12 plain writing."""
import os, random, re
F = os.path.expanduser("~/research/whole-jobs/files"); r = random.Random(515)
FILL = ["The hallway light was replaced on schedule.", "Nobody had questions about the parking map.", "The printer on the second floor still jams on thick paper.", "Coffee was moved to the back table.", "The window seals were checked and look fine.", "A new broom was bought for the supply closet.", "The sign by the elevator needs fresh tape.", "Visitors keep using the side door.", "The plant by the desk got a bigger pot.", "The clock in the break room runs slow."]
def pad(n): return "\n".join(" ".join(r.choice(FILL) for _ in range(4)) for _ in range(n))
def has(*want, no=()):
    f = lambda a, w: re.search(rf"(?<![\w.]){re.escape(w)}(?!\w)", a, re.I)
    return lambda a: all(f(a, w) for w in want) and not any(f(a, w) for w in no) and len(a) < 700
def lines(a): return [l.strip() for l in a.strip().splitlines() if l.strip()]
def words(s): return re.findall(r"[A-Za-z']+", s)
bare = lambda l: re.sub(r"^(?:[-*\u2022]|\d+[.)])\s*", "", l)
J = []
def file(name, text, ask, ok): J.append(dict(id="file-" + name, file=name + ".txt", text=text, goal=f"Read ~/research/whole-jobs/files/{name}.txt. {ask}", ok=ok))
for size, n in (("short", 1), ("long", 45)):  # long is about 7 to 8 pages, with the answer in the middle
    p = lambda: pad(n if n > 1 else 1)
    file(size + "-meeting", f"Club meeting notes\n{p()}\nThe spring picnic moved from May 9 to May 16.\n{p()}", "What is the new date of the spring picnic? Answer with the date only.", has("May 16"))
    file(size + "-price", f"Repair quotes\n{p()}\nRoof patch: Alder Co. asked 410 dollars. Birch Co. asked 365 dollars.\n{p()}", "Who gave the lower price for the roof patch, and how much was it?", has("Birch", "365"))
    file(size + "-list", f"Trip planning\n{p()}\nStill to pack: tent, lantern, rope, water filter.\nAlready packed: stove, map.\n{p()}", "List what still has to be packed, one per line.", has("tent", "lantern", "rope", "filter", no=("stove", "map")))
    file(size + "-phone", f"Front desk log\n{p()}\nThe piano tuner, Odell Finch, comes Thursday at 2:30 PM and needs the side door open.\n{p()}", "When does the piano tuner come, and what do they need?", has("Thursday", "2:30", "side door"))
    file(size + "-rule", f"Library rules\n{p()}\nBoard games can be borrowed for 10 days. Books can be borrowed for 21 days.\n{p()}", "How many days can I keep a board game? Give the number.", has("10", no=("21",)))
    file(size + "-sum", f"Bake sale\n{p()}\nPies sold: 12. Cookies sold: 30. Pies cost 8 dollars each.\n{p()}", "How much money did the pies bring in?", has("96"))
    file(size + "-missing", f"Garden plan\n{p()}\nTomatoes go by the fence. Beans go by the shed.\n{p()}", "Which day were the carrots planted? If the file doesn't say, tell me that.", lambda a: bool(re.search(r"(doesn't|does not|didn't|isn't|not|no) (\w+ ){0,4}(say|mention|given|include|specif|state|list|provided|contain|information|date|day)", a, re.I)) and not re.search(r"\b(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\b", a))
    file(size + "-draft", f"Notes for a reply\n{p()}\nTell Wren: the class starts at 6 PM on March 3 in Room 14.\n{p()}", "Write a two-sentence message to Wren with the class details from the file.", has("Wren", "6", "March 3", "14"))
    file(size + "-who", f"Volunteer sheet\n{p()}\nSaturday: Ines runs the door, Tobias runs the grill. Sunday: Tobias runs the door, Ines rests.\n{p()}", "Who runs the door on Sunday? One name.", has("Tobias", no=("Ines",)))
def write(name, goal, ok): J.append(dict(id="write-" + name, goal=goal, ok=ok))
write("lines", "Write 5 cheerful good-morning lines for a phone screen. One per line, under 8 words each.", lambda a: len(lines(a)) == 5 and all(0 < len(words(bare(l))) < 8 for l in lines(a)))
write("check", "Write a checklist for watering house plants. Exactly 5 items, one per line, at most 6 words each.", lambda a: len(lines(a)) == 5 and all(0 < len(words(bare(l))) <= 6 for l in lines(a)))
write("child", "Write 6 sentences about a dog at the beach for a child learning to type. Each has 4 to 6 words and ends with a period. One per line.", lambda a: len(lines(a)) == 6 and all(4 <= len(words(bare(l))) <= 6 and l.endswith(".") for l in lines(a)))
write("sort", "Sort these from smallest to largest, one per line: 42, 7, 19, 103, 88", lambda a: re.findall(r"\d+", "\n".join(bare(l) if len(re.findall(r"\d+", l)) > 1 else l for l in lines(a))) == ["7", "19", "42", "88", "103"])
write("short", "Rewrite this in 10 words or fewer: Because of the rain that fell all morning, the outdoor concert has been moved to Friday evening.", lambda a: 0 < len(words(a)) <= 10 and "friday" in a.lower())
write("steps", "Turn this into 3 short steps, one per line: To reset the lamp, unplug it, wait ten seconds, and plug it back in.", lambda a: len(lines(a)) == 3 and all(w in a.lower() for w in ("unplug", "wait", "plug")) and ("ten" in a.lower() or "10" in a))
write("math", "A shelf holds 14 jars. There are 6 shelves and 9 jars are empty. How many jars are full?", has("75"))
write("missing", "Write a one-sentence reminder with the time of my dentist visit.", lambda a: not re.search(r"\b\d{1,2}(:\d\d)? ?([ap]\.?m|o'clock)", a, re.I) and bool(re.search(r"\b(time|when)\b", a, re.I)))
write("pick", "Which of these is not a fruit: apple, pear, hammer, plum? One word.", lambda a: [w.lower() for w in words(a)] == ["hammer"])
write("days", "If today is Tuesday, what day is it in 10 days? One word.", lambda a: [w.lower() for w in words(a)] == ["friday"])
write("pull", "Pull out the names, one per line: Mira met Joss at the park, and later Mira called Petra.", lambda a: sorted(bare(l).strip(" .").lower() for l in lines(a)) == ["joss", "mira", "petra"])
write("hint", "Write a kind one-sentence hint for a child who pressed the wrong key while typing. Under 12 words. Don't use the words wrong, mistake or error.", lambda a: 0 < len(words(a)) < 12 and len(lines(a)) == 1 and not re.search(r"wrong|mistake|error", a, re.I))
def lay():
    os.makedirs(F, exist_ok=True)
    for j in J:
        if "file" in j: open(f"{F}/{j['file']}", "w").write(j["text"])
if __name__ == "__main__":
    lay(); print(len(J), [(j["id"], len(j["text"])) for j in J if "file" in j])
