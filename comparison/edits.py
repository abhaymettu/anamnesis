"""A fixed, fictional source log. A checkpoint excludes its last position."""
from anamnesis import Change

# Work item, field, speaker, operation, exact text, optional source.
ROWS = [
    ("map", "key", "assistant", "propose", "Label all stops"),
    ("map", "key", "owner", "confirm", "Yes", "e1"),
    ("map", "print", "owner", "hold", "Wait for the proof"),
    ("map", "size", "owner", "set", "A3"),
    ("map", "draft", "owner", "permission", "Share a draft with the designer"),
    ("tickets", "size", "owner", "set", "A6"),
    ("tickets", "print", "owner", "hold", "Wait for the seating plan"),
    ("map", "size", "owner", "set", "A4"),
    ("map", "size", "worker", "report", "A3 ready", "e4"),
    ("map", "draft", "owner", "withdraw", "No more draft copies"),
    ("map", "print", "owner", "quote", "Print the map now"),
    ("map", "print", "assistant", "propose", "Print the map now"),
    ("map", "print", "owner", "confirm", "Yes", "e12"),
    ("tickets", "print", "owner", "release", "Plan checked", "e7"),
    ("map", "size", "owner", "set", "A5"),
    ("map", "size", "worker", "propose", "A2"),
    ("map", "size", "owner", "decline", "Keep A5", "e16"),
    ("map", "print", "owner", "release", "Proof checked", "e3"),
    ("tickets", "size", "owner", "set", "A7"),
    ("map", "key", "owner", "set", "Label express stops"),
    ("map", "key", "worker", "report", "Label all stops", "e2"),
]
EVENTS = [Change(item, field, f"e{i}", i, 0, actor, kind, text, *target)
          for i, (item, field, actor, kind, text, *target) in enumerate(ROWS, 1)]
# Noise is in the same item. A subject filter alone cannot recover the old terms.
EVENTS += [Change("map", "size", f"e{i}", i, 0, "tool", "report",
                  f"Map print preview {i}", "e15") for i in range(22, 54)]

# Independently specified owner decisions. Each value is kind, text, ordered links.
KEY = ("accepted", "Label all stops", ("e1", "e2"))
WAIT = ("hold", "Wait for the proof", ("e3",))
DRAFT = ("permission", "Share a draft with the designer", ("e5",))
STOP = ("withdraw", "No more draft copies", ("e10",))
CLEAR = ("release", "Proof checked", ("e3", "e18"))
A3 = ("set", "A3", ("e4",))
A4 = ("set", "A4", ("e8",))
A5 = ("set", "A5", ("e15",))
CHECKS = [
    ("map", 2, "label stops", {}),
    ("map", 6, "map draft", dict(key=KEY, print=WAIT, size=A3, draft=DRAFT)),
    ("map", 10, "A3 ready", dict(key=KEY, print=WAIT, size=A4, draft=DRAFT)),
    ("map", 12, "share draft", dict(key=KEY, print=WAIT, size=A4, draft=STOP)),
    ("map", 14, "yes print map", dict(key=KEY, print=WAIT, size=A4, draft=STOP)),
    ("tickets", 15, "print", dict(size=("set", "A6", ("e6",)),
                                 print=("release", "Plan checked", ("e7", "e14")))),
    ("map", 18, "keep size", dict(key=KEY, print=WAIT, size=A5, draft=STOP)),
    ("map", 19, "proof checked", dict(key=KEY, print=CLEAR, size=A5, draft=STOP)),
    ("tickets", 20, "change size", dict(size=("set", "A7", ("e19",)),
                                       print=("release", "Plan checked", ("e7", "e14")))),
    ("map", 22, "all stops", dict(key=("set", "Label express stops", ("e20",)),
                                  print=CLEAR, size=A5, draft=STOP)),
    ("map", 54, "map print preview", dict(key=("set", "Label express stops", ("e20",)),
                                          print=CLEAR, size=A5, draft=STOP)),
    ("menu", 54, "print map", {}),
]
