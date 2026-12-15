# What changes after a correction?

Run from the checkout after [installation](../README.md#try-it).

```sh
.venv/bin/python comparison/run.py
.venv/bin/python comparison/run.py --json
```

The first command reports counts and median microseconds per case across 31 warm batches. It times selection and evaluation, excluding scoring and printing. The second prints per-case outcomes without timings. [Tests](../tests/test_comparison.py) check the expected source links, recompute the counts by set difference and check exactly which research cases failed.

Both tests use fictional, structured inputs. Zero model calls and zero network requests. They measure what an already attributed record can support. They do not measure language understanding or the quality of an agent's answers.

## Changes to a map and tickets

[53 events](edits.py) include a short confirmation, a withdrawal, a hold, a separate release, a rejected offer, two stale worker reports and 32 previews. Twelve checkpoints ask for all current owner terms, including an absent item and a proposal before its reply. Only records before the checkpoint are visible.

All methods receive the same item filter, roles and links. Each applies the same decision rules to the records it retains. `frozen` stops updating after event 9. `last6` keeps the latest six events. `rank6` orders by unique query words shared with the field and text, breaking ties by recency. `last_per_field` retains the latest unquoted owner event per field and its direct target. `replay` reads the complete item prefix.

| Method | Exact / 12 | Lost / 36 | Extra | Stale permission | Input bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| frozen | 4 | 18 | 18 | 6 | 8,206 |
| last6 | 5 | 17 | 3 | 0 | 7,761 |
| rank6 | 5 | 17 | 0 | 0 | 7,738 |
| last_per_field | 7 | 6 | 2 | 0 | 7,501 |
| replay | **12** | **0** | **0** | 0 | 19,247 |

The unit is (field, kind, text, ordered sources). A wrong value counts as one loss and one extra. A stale permission counts once per affected checkpoint. These are historical statements. None authorizes action. Input bytes count the selected events as compact JSON summed over checkpoints, after scanning and before evaluation.

Full replay read 135 events across the 12 requests, compared with 53 for the field strategy. That buys access to older links. At checkpoint 14 the latest owner event on printing is “Yes”. Following its proposal alone loses the older hold. The full history keeps it. The experiment gives replay a larger input budget. It does not establish the best retrieval policy at a fixed budget.

## Should a measurement be reused?

[24 cases](studies.py) change the target, exposure history, timing of the plan, reason for a retry or dependency rule. All methods receive the same records and graph. `status` trusts a prior supported or failed verdict, while preserving stale and disputed statuses. `conditions` additionally requires the stated premises to match. `scope` also checks commitment, sample exposure and the reason for repeating a failure.

| Method | Exact / 24 | False use | Missed use | Missed retry | Spurious retry |
| --- | ---: | ---: | ---: | ---: | ---: |
| status | 12 | 7 | 1 | 1 | 0 |
| conditions | 18 | 4 | 1 | 1 | 0 |
| scope | **23** | **0** | 1 | **0** | 0 |

All three miss case 24. A and C use the red sample. B uses blue. A or B would suffice, and the result needs replication with C. The reader combines A and B into {red, blue}, sees an overlap with C and asks for repair. B and C would work. Where both pairs were planned in advance, declare them explicitly as `any(replicate(A,C), replicate(B,C))`. [The test](../tests/test_evidence.py) checks both forms. Choosing pairs after seeing the outcome would change the design.

These counts are regression checks on a deliberately small set. Repeated checkpoints share records. There is no estimate of population accuracy or improvement on unseen work.
