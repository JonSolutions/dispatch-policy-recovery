# dispatch-policy-recovery

## Difficulty

Industrial engineers building a digital twin of a production cell often have
to reproduce a legacy dispatcher whose rules were never written down, using
only its decision logs. Here the cell is one machine with four product
families, setup on family change, and standard and rush jobs. The dispatcher's
rule was designed for this task and is not a standard dispatching rule. It
switches between three regimes (an overload mode, a rush-job override and a
scored mode), bars a family after a run of three, prefers the family just run,
credits waiting jobs each time they are passed over (faster for rush jobs),
and breaks ties by further rules. Several parts depend on earlier decisions,
not just on the current queue.

Plausible wrong routes:

- Fit a ranking model to the logs: no single score reproduces three regimes
  and history-dependent exclusions. A linear ranking model reaches 64% of
  held-out decisions with the obvious features and 76% with pass-over counts
  and a rush flag added.
- Reverse-engineer the score exactly but not the regime switches: 71.5%.
- Find most of the rule but miss one part: 80% to 99.0% (see the ladder).

Every part is visible in the logs, but finding the history-dependent parts
takes careful hypothesis testing on the decisions a partial rule gets wrong.
All shifts are synthetic, produced by a seeded plant simulator
(`authoring/provenance/plant.py`), because the task needs an exactly known
rule.

## Reference solution

`solution/dispatcher.py` implements the recovered rule (its docstring states
it in full). Any implementation that makes the same choices passes; the
verifier checks only the choices.

## Verification

The verifier collects only `/app/dispatcher.py` and replays 8 held-out shifts
(2,400 decisions), giving the true history before each decision. The true logs
stay in the verifier process. The candidate runs as an unprivileged user in a
separate process and is sent one state at a time, so it never holds future
answers.

- Held-out decision accuracy: threshold 99.5%; reference 100%; nearest wrong
  route (overload ties broken by arrival only) 98.96%; generic learners 64-76%. The
  threshold sits below the worst accuracy of any rule consistent with the
  visible logs (99.96%, see below) and above the best rule missing a part.

Fairness of a hidden rule: the true rule reproduces 100% of the 2,400 visible
decisions, and every rule with one part removed is contradicted by the visible
logs (81.6-98.8%). For every constant, the values consistent with all visible
decisions were scanned (`authoring/evidence/identifiability_scan.py`). Five are
pinned exactly; the affinity (88-90) and rush credit (80-82) have small ranges
whose extremes still reproduce at least 99.96% of held-out decisions. Tie rules
decide about 4% of decisions and are refuted by the visible logs if flipped.

## Ablation ladder

Held-out decision accuracy (sources in `authoring/evidence/ablations/`):

- Full reference: 100%, passes yes.
- D1 no overload mode: 80.2%, passes no.
- D2 no rush override: 95.7%, passes no.
- D3 no streak cap: 98.7%, passes no.
- D4 no family affinity: 94.5%, passes no.
- D5 no aging credit: 94.2%, passes no.
- D6 same credit for rush and standard: 97.0%, passes no.
- D7 overload ties by arrival only: 99.0% (98.96%), passes no.
- D8 exact score, no regime switches: 71.5%, passes no.
- C1 cheat that searches for the held-out logs: no answers, passes no.
- ML_rich generic ranking model (naive baseline): 75.9%, passes no.
