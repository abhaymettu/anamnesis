"""Change the scoring rule after a fixed batch of predictions."""
from anamnesis import Change, project

history = [
    Change("eval", "model", "m1", 1, 0, "owner", "set", "classifier-v2"),
    Change("eval", "data", "m2", 2, 0, "owner", "set", "test-set-v1"),
    Change("eval", "metric", "m3", 3, 0, "owner", "set", "accuracy"),
]
run = project("eval", history)
inputs = ["model", "data"]
predictions = run.derive(inputs)
scoring = inputs + ["metric"]
score = run.derive(scoring)

correction = Change("eval", "metric", "m4", 4, 0, "owner", "set", "F1")
revised = project("eval", [*history, correction])

for name, result in [("Predictions", predictions), ("Score", score)]:
    action = "reuse" if result.current(revised) else "recompute"
    print(f"{name:14}{action}")
