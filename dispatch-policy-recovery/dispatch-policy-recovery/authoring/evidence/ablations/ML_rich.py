# BASELINE ML_rich: linear ranking model fitted to the visible logs (generic learner)
W = [-0.00717556618144848, 0.6169128273412632, 0.805577371682426, 0.42667682608803714, -0.10882134886946321, -0.03431239434574718, 1.3445863787258137, -0.16602799385544495]

def choose(state):
    now = state["now"]; W_ = state["waiting"]; hist = state["history"]; jobs = state["jobs"]
    last = jobs[hist[-1]["chosen"]]["family"] if hist else None
    cnt = {j["id"]: 0 for j in W_}
    for d in hist:
        for jid in d["waiting"]:
            if jid in cnt and jid != d["chosen"]:
                cnt[jid] += 1
    def s(j):
        rush = j["cls"] == "rush"
        f = [j["due"] - now, j["proc"], float(j["family"] == last), float(rush), cnt[j["id"]],
             cnt[j["id"]] * rush, float(rush and j["due"] - now < 70), len(W_) * j["proc"]]
        return sum(a * b for a, b in zip(W, f))
    return max(W_, key=s)["id"]
