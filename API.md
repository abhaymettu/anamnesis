# Input contract

## Replay one item

`project(item, events, before=None)` reads `Change(item, field, ref, time, sequence, actor, kind, text, target="", span=0)`. Pass `before` by keyword for a historical replay. It is an exclusive integer event time. Events sort by time, sequence and span. Use a unique source reference per (time, sequence). Multiple excerpts of one message may have distinct fields or spans. Exact replays collapse. A conflicting identity raises `ValueError`.

Supply the item, field, actor, event type, original excerpt and any target from a trusted reader. The library does no extraction. A message saying “owner” cannot establish its own speaker. Partition items before disclosing the result. A single code path can mix unrelated material if its caller reuses the same item key.

| Event | Meaning |
| --- | --- |
| `propose` | An assistant, worker or owner suggests a value. It stays separate. |
| `confirm` | An owner reply must target the current proposal for this field. Both links survive. Existing holds, permissions and withdrawals block a confirmation. |
| `decline` or `clarify` | The owner targets the offer. The existing decision stays in place. |
| `set` | An owner replaces one field. Keep distinct requirements in distinct fields. |
| `hold` or `release` | The hold remains through ordinary edits. Only an owner release targeting that hold can lift it. |
| `permission`, `withdraw` or `expire` | Record the owner's statement. Expiry targets an existing permission. No event executes an action. |
| `quote` | An excerpt of quoted material cannot make a decision. |
| `report` | An assistant, worker or tool reports an observation. A target binds it to the latest source of a term. |

Inspect `terms`, `suggestions`, `reports`, `retired` and `unresolved` separately. An unresolved source remains visible until the input is repaired. Keep a direct link to the original message. A term marked `release` says which hold ended. It implies no other authority.

`view.derive()` tracks the whole active view, including newly added fields. `view.derive(["key"])` tracks a fragment. Rebuild the artifact if `dependency.current(new_view)` is false. Changing the unresolved list also invalidates fragments. A version covers field, kind, text and links. It cannot detect a changed external file behind an unchanged link or a dependency the caller left out. Never cache the original source only in a derived result.

## Check a measurement

Call `assess(balance, design, given, exposed, retry=None)` on one verified record. Validate source versions and exclude future observations and reviews **before** calling. Use `held` for a supported result, `failed` for a checked failure, `disputed` for a live objection. An unknown balance needs repair.

`Design(mode, locked, opened, groups, conditions)` uses `precommitted` or `selected`, two positions in one event order, a nonempty frozen set of sample labels and a map of required premises. `given` contains current values in the same vocabulary. Include the target and population when relevant. Include stable source identities alongside sample groups when the same observation might be counted twice. Supply immutable snapshots for the duration of the read.

`exposed` is the union of groups inspected before or at first opening, excluding that opening itself. `frozenset()` asserts known clean coverage. `None` means coverage is unknown. The function cannot detect missing history or validate source labels.

| Result | Next step |
| --- | --- |
| `use` | Scope and available checks match. Read the cited material before relying on it. |
| `explore` | Restrict the interpretation to exploratory use. Selection, late commitment or exposure can cause this. |
| `skip` | The recorded failure conditions still apply. |
| `retry` | All and only the named conditions in `Retry(when, reason)` changed to the specified values. Inspect the reason. |
| `repair` | Recover missing evidence or address the changed premise. |
| `review` | Resolve a challenge or disagreement. |
| `unavailable` | The reader found no eligible source. |

## Combine evidence

`resolve(goal, steps, read)` takes a mapping of named steps and a function returning one `Finding` per terminal ID. Have `read` return `Finding("unavailable")` for missing evidence. Keep sources in the caller's snapshot keyed by that ID. The result maps every reached ID to its finding, including unsuccessful branches. No unrelated branch is read. Cycles and repeated children in one step are rejected.

Use `("all", "a", "b")` for required components, `any` for sufficient alternatives, `agree` for judgments about the same claim and `replicate` for positive results whose groups must also be disjoint. Disjoint labels alone cannot establish statistical independence. Successful alternatives contribute the union of their groups, so a replication over alternatives can require unnecessary repair. [The comparison](comparison/README.md) shows the exact failing case.

## Repair a reading

Two papers have different titles. A reader recorded the second title as its sample ID. Both papers still say `R-42`. Checking their file hashes alone leaves the mistake in place.

Run `.venv/bin/python examples/repair.py`. The [example](examples/repair.py) keeps a third paper as a separate source of support.

```text
replication use -> repair
effect use -> use
reason shared samples or source
rechecked south replication effect
```

```python
before = track("effect", steps, read)
incident = before.challenge("south", "contradiction", "overlap-1")
after = before.repair(incident, papers.get, verify)
```

**You supply** the dependency graph, stable source IDs, exact original bytes, initial findings and a reason to check one of them. `read(key)` returns `Reading.capture(ref, raw_bytes, finding)`. Use a distinct key for each interpretation. Keep sources, dates, access rules and durable history in your own system. Use a consistent snapshot for each call.

**Anamnesis** runs `resolve` once and indexes the reachable edges. On a challenge it calls your `reopen(ref)` for just that reference, compares the bytes with the recorded SHA-256 and calls `verify(key, raw_bytes)` only on a match. The verifier must check the meaning against the original evidence. In this example it reads the cohort field. Anamnesis cannot discover a mislabeled cohort on its own.

| Check | History status | Current leaf |
| --- | --- | --- |
| `reopen` returns `None` | `missing` | `unavailable` |
| Different bytes | `changed` | `repair`. Bind the new version in a fresh snapshot. |
| `verify` returns `None` | `unresolved` | `review` |
| `verify` returns a `review` or `unavailable` finding | `unresolved` | The returned finding |
| Other verified finding | `confirmed` or `corrected` | The returned finding |

Pick `contradiction`, `correction` or `failed_reuse` as the cause. Give each incident a unique ID. Replaying an incident against its resulting snapshot returns the same object without calling either function. Use a new ID to check again, including after a missing source returns. A conflicting ID or a delayed challenge against a replaced reading raises `ValueError`. A callback exception propagates and leaves the original snapshot intact.

Inspect `after.history[-1]` for the challenge, its prior finding, the result, and the `rechecked` and `changed` keys. Only dependents of changed findings need evaluation. A route can lose support while an alternative survives. The new snapshot copies the findings map and appends to history, so size each graph to the work in question. No decision, hold, permission or source is edited. Preserve the returned snapshot or replay its inputs to carry repairs across processes.
