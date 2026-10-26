"""Legacy dispatcher (the hidden rule) and the plant that produced its logs.

Authoring and verifier use only; never shipped to the agent.

Plant: one machine; jobs of families A-E arrive over time; switching family
costs a setup. Whenever the machine is free and jobs are waiting, the
dispatcher picks one. The log records, at each decision, the time, the ids
waiting and the id chosen.

Hidden rule (applied in this order):
 1. Overload: with OVERLOAD or more jobs waiting, pick the shortest
    processing time; ties -> same family as the last job, then lowest id.
 2. Rush override: rush jobs due within RUSH_WINDOW minutes of now take
    precedence; among them, the shortest, then earliest due date.
 3. Streak cap: after STREAK consecutive jobs of one family, that family is
    not eligible if any other family is waiting.
 4. Score (lowest wins): due - now - P_WEIGHT * proc - AFFINITY * [same family
    as last job] - credit, where credit = CREDIT[class] * (number of earlier
    decisions at which the job was waiting and not picked). Ties -> lowest id.
"""
import json
import numpy as np

OVERLOAD = 6
RUSH_WINDOW = 70.0
STREAK = 3
P_WEIGHT = 4.0
AFFINITY = 90.0
CREDIT = {"std": 10.0, "rush": 80.0}
SETUP = 6.0
FAMILIES = "ABCD"
FAM_P = [0.34, 0.28, 0.22, 0.16]
RUSH_FRAC = 0.35
RUSH_SLACK = (30.0, 150.0)
STD_SLACK = (40.0, 220.0)


def bypass_counts(history, waiting_ids):
    cnt = {j: 0 for j in waiting_ids}
    for h in history:
        for j in h["waiting"]:
            if j in cnt and j != h["chosen"]:
                cnt[j] += 1
    return cnt


def choose(state, params=None):
    """state: now, waiting (list of job dicts), history (list of
    {time, waiting, chosen}), jobs (id -> job dict)."""
    P = dict(OVERLOAD=OVERLOAD, RUSH_WINDOW=RUSH_WINDOW, STREAK=STREAK, P_WEIGHT=P_WEIGHT,
             AFFINITY=AFFINITY, CREDIT=CREDIT, use_overload=True, use_rush=True,
             use_streak=True, use_affinity=True, use_credit=True, class_credit=True)
    if params:
        P.update(params)
    now = state["now"]
    W = state["waiting"]
    hist = state["history"]
    jobs = state["jobs"]
    last_fam = jobs[hist[-1]["chosen"]]["family"] if hist else None
    if P["use_overload"] and len(W) >= P["OVERLOAD"]:
        return min(W, key=lambda j: (j["proc"], 0 if j["family"] == last_fam else 1, j["id"]))["id"]
    if P["use_rush"]:
        urgent = [j for j in W if j["cls"] == "rush" and j["due"] - now < P["RUSH_WINDOW"]]
        if urgent:
            return min(urgent, key=lambda j: (j["proc"], j["due"], j["id"]))["id"]
    cand = W
    if P["use_streak"] and len(hist) >= P["STREAK"]:
        fams = {jobs[h["chosen"]]["family"] for h in hist[-P["STREAK"]:]}
        if len(fams) == 1:
            f = fams.pop()
            others = [j for j in W if j["family"] != f]
            if others:
                cand = others
    b = bypass_counts(hist, [j["id"] for j in cand]) if P["use_credit"] else {}

    def score(j):
        s = j["due"] - now - P["P_WEIGHT"] * j["proc"]
        if P["use_affinity"] and j["family"] == last_fam:
            s -= P["AFFINITY"]
        if P["use_credit"]:
            rate = P["CREDIT"][j["cls"]] if P["class_credit"] else P["CREDIT"]["std"]
            s -= rate * b[j["id"]]
        return s
    return min(cand, key=lambda j: (score(j), j["id"]))["id"]


def make_jobs(seed, n_jobs=300, busy_mean=16.0, quiet_mean=24.0):
    r = np.random.default_rng(seed)
    jobs, t = [], 0.0
    for i in range(n_jobs):
        busy = (int(t // 240) % 2) == 0          # alternating busy / quiet shifts
        t += float(r.exponential(busy_mean if busy else quiet_mean))
        cls = "rush" if r.random() < RUSH_FRAC else "std"
        proc = int(r.integers(4, 22))
        slack = float(r.uniform(*RUSH_SLACK) if cls == "rush" else r.uniform(*STD_SLACK))
        fam = str(r.choice(list(FAMILIES), p=FAM_P))
        jobs.append({"id": f"J{i + 1:04d}", "family": fam, "cls": cls, "proc": proc,
                     "arrival": round(t, 1), "due": round(t + slack, 1)})
    return jobs


def run(jobs, chooser=None):
    chooser = chooser or choose
    byid = {j["id"]: j for j in jobs}
    decisions, waiting, k = [], [], 0
    now, last_fam = 0.0, None
    while k < len(jobs) or waiting:
        while k < len(jobs) and jobs[k]["arrival"] <= now + 1e-9:
            waiting.append(jobs[k]); k += 1
        if not waiting:
            now = jobs[k]["arrival"]; continue
        state = {"now": round(now, 1), "waiting": list(waiting), "history": decisions, "jobs": byid}
        cid = chooser(state)
        decisions.append({"time": round(now, 1), "waiting": [j["id"] for j in waiting], "chosen": cid})
        job = byid[cid]
        waiting = [j for j in waiting if j["id"] != cid]
        now += (SETUP if (last_fam is not None and job["family"] != last_fam) else 0.0) + job["proc"]
        now = round(now, 1)
        last_fam = job["family"]
    return {"jobs": jobs, "decisions": decisions}


def simulate(seed, **kw):
    return run(make_jobs(seed, **kw))


def replay(stream, chooser, **kw):
    """Per-decision accuracy of `chooser` given the true history."""
    byid = {j["id"]: j for j in stream["jobs"]}
    hits = 0
    for i, d in enumerate(stream["decisions"]):
        state = {"now": d["time"], "waiting": [byid[j] for j in d["waiting"]],
                 "history": stream["decisions"][:i], "jobs": byid}
        hits += chooser(state, **kw) == d["chosen"]
    return hits / len(stream["decisions"])
