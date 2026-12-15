# Working on Anamnesis

Use Python 3.10+ and the [clean setup](README.md#try-it) from the checkout root. The build uses setuptools. Installation can download build tools. Once installed, every command below runs locally without credentials or a service.

| Run from the checkout | Expect |
| --- | --- |
| `.venv/bin/python examples/changes.py` | The sheet needs rebuilding. The legend stays current. |
| `.venv/bin/python examples/aba.py` | Ends in `ABA CHECK PASSED`. The late report only retires when its target identifies the old request. |
| `.venv/bin/python examples/study.py` | `any` gives `use`, `replicate` gives `repair`, then `skip`, `retry` and `repair`. |
| `.venv/bin/python -m unittest discover -s tests -v` | 16 tests ending in `OK` |
| `.venv/bin/python comparison/run.py` | The [comparison](comparison/README.md) counts match. Timings vary. |
| `.venv/bin/python comparison/run.py --json` | Each row carries the expected and actual result. |

`src/anamnesis/decision_view.py` replays events. `evidence_use.py` handles one record. `support_graph.py` joins the checks for a goal. Read the [input contract](API.md) before changing them.

- Keep history immutable. Preserve source IDs on a confirmation, the old and current states on a correction, and the separate role of reports. A field change must leave unrelated dependencies reusable.
- Distinguish unknown exposure from an empty set. Keep a challenge visible. Do not silently turn an old failure into permission to retry.
- The fixtures are fictional and fixed. Keep unsuccessful cases visible. Add a separate case for a new behavior. A change to the results needs an explanation and a fresh recount.
- Reinstall with `.venv/bin/python -m pip install .` after editing package files. Packaging may create `build/`, `src/*.egg-info/` or caches. Keep build products out of Git. Include `LICENSE` and `NOTICE` in distributions. Discard the disposable environment and those generated directories to start over.
