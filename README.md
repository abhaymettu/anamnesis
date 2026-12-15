# Anamnesis

Anamnesis is a Python library for agent memory. It reconstructs decisions from their history, tracks which results depend on them, and checks whether the evidence still supports a claim.

Your agent supplies [structured records](API.md). You keep your existing storage and search. Anamnesis runs locally with no model calls or runtime dependencies.

## What survives a correction?

Your agent just classified 10,000 examples. You asked for accuracy. You meant F1.

![The model and data are unchanged, so keep the predictions. Switching from accuracy to F1 means only the score needs recomputing.](examples/metric.svg)

The expensive part is already done. Record the inputs to each result and you can check what needs to run again.

```python
inputs = ["model", "data"]
predictions = run.derive(inputs)
scoring = inputs + ["metric"]
score = run.derive(scoring)

# After switching to F1
predictions.current(revised) # True
score.current(revised)       # False
```

Anamnesis compares the exact source revisions behind each input. It can only check dependencies you record.

## Why track sources?

**Decisions.** A “yes” only makes sense alongside the [proposal it accepts](examples/changes.py). Anamnesis keeps both messages linked.

**Handoffs.** You ask for A, switch to B, then ask for A again. A worker reports “A finished.” The [request ID](examples/aba.py) tells you which A it finished.

**Research.** Two papers report the same effect. If they used the same participants, the finding can stand while the [claim of independent replication](API.md#combine-evidence) needs review. [Recheck one paper](examples/repair.py) and Anamnesis updates the results that depend on how you read it.

## Try it

Run the [full example](examples/metric.py) from the repo root with Python 3.10+ on macOS or Linux.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python examples/metric.py
```

```text
Predictions   reuse
Score         recompute
```

[API](API.md) · [Comparisons and known misses](comparison/README.md) · [Credits](CREDITS.md) · [Apache 2.0](LICENSE)
