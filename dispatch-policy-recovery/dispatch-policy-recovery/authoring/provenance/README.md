# Provenance

- `plant.py`: the hidden dispatcher rule and the plant simulator (one machine,
  families A-D with a 6-minute setup on family change, standard and rush jobs,
  alternating busy and quiet periods).
- `generate_logs.py`: regenerates all shifts byte-for-byte. Visible shifts
  01-08 use seeds 11-18; held-out shifts 01-08 use seeds 5001-5008.
