"""One test used an old target. An independent measurement still fits."""
from anamnesis import Design, Retry, assess, resolve

def test(target, group):
    return Design("precommitted", 1, 3, frozenset([group]), {"target": target})

question = {"target": "startup"}
findings = {
    "a": assess("held", test("throughput", "east"), question, frozenset()),
    "b": assess("held", test("startup", "west"), question, frozenset()),
}
for rule in ("any", "replicate"):
    result = resolve("claim", {"claim": (rule, "a", "b")}, findings.get)
    print(rule, result["claim"].action, sep=" | ")

failure = Design("precommitted", 1, 2, frozenset(["west"]), {"reader": "v1"})
remedy = Retry({"reader": "v2"}, "v2 fixes the missing column")
for reader in ("v1", "v2", "v3"):
    finding = assess("failed", failure, {"reader": reader}, frozenset(), remedy)
    print(reader, finding.action, finding.reasons[0], sep=" | ")
