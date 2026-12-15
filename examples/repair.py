"""Two papers, one cohort. Recheck the paper whose label came from its title."""
import json

from anamnesis import Finding, Reading, track


def sample(label):
    return Finding("use", groups=frozenset([label]))


papers = {
    "north": b'{"paper":"north","cohort":"R-42"}',
    "south": b'{"paper":"south","cohort":"R-42"}',
    "east": b'{"paper":"east","cohort":"E-17"}',
}
labels = {"north": "R-42", "south": "south", "east": "E-17"}
steps = {
    "replication": ("replicate", "north", "south"),
    "effect": ("any", "replication", "east"),
}


def read(key):
    return Reading.capture(key, papers[key], sample(labels[key]))


def verify(key, raw):
    paper = json.loads(raw)
    if paper["paper"] == key and paper.get("cohort"):
        return sample(paper["cohort"])
    return None


before = track("effect", steps, read)
incident = before.challenge("south", "contradiction", "overlap-1")
after = before.repair(incident, papers.get, verify)

for key in ("replication", "effect"):
    print(key, before.findings[key].action, "->", after.findings[key].action)
print("reason", *after.findings["replication"].reasons)
print("rechecked", *after.history[-1].rechecked)
assert after.repair(incident, papers.get, verify) is after
