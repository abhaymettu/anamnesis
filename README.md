# Anamnesis

Anamnesis tracks **which results an AI agent can reuse** when its instructions change.

Your agent just classified 10,000 examples. You asked for accuracy. You meant F1.

![The model and data are unchanged, so keep the predictions. Switching from accuracy to F1 means only the score needs recomputing.](examples/metric.svg)

Keep the predictions. Recompute the score. To make that distinction, record what each result depends on when you compute it.

```python
inputs = ["model", "data"]
predictions = run.derive(inputs)
scoring = inputs + ["metric"]
score = run.derive(scoring)

# After switching to F1
predictions.current(revised)  # True
score.current(revised)        # False
```

Anamnesis compares the exact [source revisions](API.md#replay-one-item) behind those inputs. The check runs locally with no model calls or database. It can only check dependencies you record.

## Why track sources?

**Two identical requests can mean different work.** You ask for A, switch to B, then ask for A again. A worker reports “A finished.” The [request ID](examples/aba.py) tells you which A it finished.

**Two papers can describe one experiment.** If they share a sample, Anamnesis can keep the finding and flag the [replication claim](API.md#combine-evidence) for review.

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
