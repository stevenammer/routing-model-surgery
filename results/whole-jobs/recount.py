import json,random,collections
R=[json.loads(l) for l in open("rows.jsonl")]
print(len(R),len({(r["id"],r["rep"],r["way"]) for r in R}),collections.Counter(r["status"] for r in R),"errors",sum(bool(r["error"]) for r in R))
W=["today","opens","opens, thinks"]
def tab(f):
    d=collections.defaultdict(lambda:collections.defaultdict(list))
    for r in R:
        if f(r["id"]): d[r["id"]][r["way"]].append(bool(r["right"]) and not r["up"])
    return d
def diff(f,a,b):
    d=tab(f);v=[100*(sum(x[a])/len(x[a])-sum(x[b])/len(x[b])) for x in d.values()]
    g=random.Random(5);m=sorted(sum(g.choices(v,k=len(v)))/len(v) for _ in range(20000))
    return len(v),round(sum(v)/len(v),1),round(m[500],1),round(m[19499],1)
fi=lambda i:i.startswith("file")
print("Q1",diff(fi,W[1],W[0]));print("Q2",diff(lambda i:True,W[2],W[1]));print("writing",diff(lambda i:not fi(i),W[2],W[1]))
print("opened, file jobs:",{w:collections.Counter(r["opened"] for r in R if fi(r["id"]) and r["way"]==w) for w in W})
