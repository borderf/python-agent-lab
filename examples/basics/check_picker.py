from catalog import load_events
from picker import Preference

rows = load_events()
for budget, inside, expected in [
    (0, False, ["bird", "draw"]),
    (38, True, ["draw"]),
    (39, True, ["blue", "draw"]),
]:
    result = Preference(budget, inside).apply(rows)
    actual = [row["id"] for row in result]
    assert actual == expected, (budget, inside, actual)
print("3 个例子都通过了")
