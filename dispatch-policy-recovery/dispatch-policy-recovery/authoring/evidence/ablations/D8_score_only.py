# ABLATION D8_score_only: exact score (affinity and class credits) but none of the regime switches
"""Reproduction of the legacy finishing-cell dispatcher (reference solution).

Recovered from the decision logs; every rule below is contradicted by the
logs if removed or changed beyond the stated constants.

  1. Overload: with 6 or more jobs waiting, run the shortest job; ties go to
     the family just run, then to the earliest arrival.
  2. Rush override: rush jobs due within 70 minutes of now go first; among
     them, the shortest, then the earliest due, then the earliest arrival.
  3. Streak cap: after 3 consecutive jobs of one family, that family is
     skipped whenever another family is waiting.
  4. Otherwise the lowest score wins (ties: earliest arrival):
        due - now - 4 * proc - 90 * [same family as the job just run]
            - credit * (times this job was waiting and passed over)
     with credit 10 for standard jobs and 80 for rush jobs.
"""


def _passed_over(history, ids):
    count = dict.fromkeys(ids, 0)
    for decision in history:
        for job_id in decision["waiting"]:
            if job_id in count and job_id != decision["chosen"]:
                count[job_id] += 1
    return count


def choose(state):
    now = state["now"]
    waiting = state["waiting"]
    history = state["history"]
    jobs = state["jobs"]
    last_family = jobs[history[-1]["chosen"]]["family"] if history else None

    if False:
        return min(waiting, key=lambda j: (j["proc"], j["family"] != last_family, j["id"]))["id"]

    urgent = [j for j in waiting if j["cls"] == "rush" and j["due"] - now < 70]
    if False:
        return min(urgent, key=lambda j: (j["proc"], j["due"], j["id"]))["id"]

    candidates = waiting
    if False:
        recent = {jobs[d["chosen"]]["family"] for d in history[-3:]}
        if len(recent) == 1:
            others = [j for j in waiting if j["family"] not in recent]
            if others:
                candidates = others

    passed = _passed_over(history, [j["id"] for j in candidates])

    def score(j):
        s = j["due"] - now - 4 * j["proc"]
        if j["family"] == last_family:
            s -= 90
        s -= (80 if j["cls"] == "rush" else 10) * passed[j["id"]]
        return s

    return min(candidates, key=lambda j: (score(j), j["id"]))["id"]
