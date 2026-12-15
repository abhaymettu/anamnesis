"""The sheet size changes after the map and legend are ready."""
from anamnesis import Change, project

history = [
    Change("map", "key", "m1", 1, 0, "assistant", "propose", "Label every stop"),
    Change("map", "key", "m2", 2, 0, "owner", "confirm", "Yes", target="m1"),
    Change("map", "print", "m3", 3, 0, "owner", "hold", "Wait for the proof"),
    Change("map", "size", "m4", 4, 0, "owner", "set", "A3"),
    Change("map", "size", "m5", 5, 0, "owner", "set", "A4"),
    Change("map", "size", "m6", 6, 0, "worker", "report", "A3 ready", target="m4"),
    Change("map", "print", "m7", 7, 0, "owner", "quote", "Print it now"),
]
first = project("map", history, before=5)
sheet = first.derive(["size", "key"])
legend = first.derive(["key"])
current = project("map", history)
for term in current.terms:
    print(term.field, term.text, "+".join(term.sources), sep=" | ")
print("Reuse sheet?", sheet.current(current))
print("Reuse legend?", legend.current(current))
