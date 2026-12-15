# Anamnesis

Anamnesis is a Python library for agent memory. It tracks the exact source revisions a result depends on. Change a map from A3 to A4 and the sheet needs rebuilding. Can you still use the legend?

## Try it

With Git, Python 3.10+ and `venv` on macOS or Linux, run

```sh
git clone https://github.com/abhaymettu/anamnesis.git
cd anamnesis
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python examples/changes.py
```

```text
key | Label every stop | m1+m2
print | Wait for the proof | m3
size | A4 | m5
Reuse sheet? False
Reuse legend? True
```

The [seven source records](examples/changes.py) include an offer, a one-word “Yes”, a hold on printing, a size change and a late report that the old sheet is ready. The offer supplies the wording. The reply accepts it. You can follow both links.

The sheet depends on two fields. The legend depends on one. Here’s the check from the example, using its `history` list.

```python
from anamnesis import project

first = project("map", history, before=5)
sheet = first.derive(["size", "key"])
legend = first.derive(["key"])
current = project("map", history)

assert not sheet.current(current)
assert legend.current(current)
```

Remove `target="m4"` from the late report. It now appears in `current.reports` because the library can’t tell which sheet it describes. Supply verified speakers, fields, links and event order. Keep the originals. Anamnesis has no database, model calls or authority to act.

[Run A → Run B → Run A](examples/aba.py) shows why identical instructions can still refer to different requests.

[The research example](examples/study.py) checks a different dependency. If one measurement used the wrong target, another may still support the claim. A replication needs both.

[API and limits](API.md) · [Reproducible comparisons](comparison/README.md) · [Credits](CREDITS.md) · [Apache-2.0](LICENSE)
