# Dispatcher decision logs

Each `shiftNN.json` is one shift on the finishing cell. The cell is a single
machine that processes one job at a time. Jobs belong to one of four product
families (`A`-`D`). Changing family between consecutive jobs costs a 6-minute
setup before the next job starts. Every job is either `std` (standard) or
`rush`.

Whenever the machine becomes free and at least one job is waiting, the legacy
dispatcher picks the next job to run. It is deterministic. Its choice depends
only on information in the log: the current time, the waiting jobs and their
attributes, and the decisions already made earlier in the same shift. Each
shift starts fresh.

## Format

```
{
  "shift": "shift01",
  "jobs": [ {"id": "J0001", "family": "A", "cls": "std", "proc": 12,
             "arrival": 3.1, "due": 181.4}, ... ],
  "decisions": [ {"time": 3.1, "waiting": ["J0001"], "chosen": "J0001"}, ... ]
}
```

- `proc`: processing time in minutes (setup excluded).
- `arrival`, `due`, `time`: minutes since the start of the shift, to 0.1 min.
- Job ids are assigned in order of arrival.
- `decisions` are in time order. `waiting` lists every job that had arrived
  and was not yet processed at that moment, in arrival order. `chosen` is the
  job the dispatcher started next.
