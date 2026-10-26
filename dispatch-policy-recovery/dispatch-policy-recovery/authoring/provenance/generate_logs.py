"""Regenerate every shift from the seeded plant simulator.

    python3 generate_logs.py            (run from this directory)

Visible shifts (environment/logs/shift01-08) use seeds 11-18; held-out shifts
(tests/heldout/heldout01-08) use seeds 5001-5008.  The hidden rule and the
plant are in plant.py.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plant as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for i, seed in enumerate(range(11, 19), 1):
    s = P.simulate(seed)
    json.dump({"shift": f"shift{i:02d}", **s}, open(f"{ROOT}/environment/logs/shift{i:02d}.json", "w"), separators=(",", ":"))
for i, seed in enumerate(range(5001, 5009), 1):
    s = P.simulate(seed)
    json.dump({"shift": f"heldout{i:02d}", **s}, open(f"{ROOT}/tests/heldout/heldout{i:02d}.json", "w"), separators=(",", ":"))
print("regenerated 8 visible and 8 held-out shifts")
