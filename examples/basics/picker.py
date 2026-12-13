from dataclasses import dataclass
from catalog import load_events
from filters import select_events

@dataclass(frozen=True)
class Preference:
    budget: int
    inside_only: bool

    def apply(self, rows: list[dict]) -> list[dict]:
        if self.budget < 0:
            raise ValueError("预算不能是负数")
        return select_events(rows, self.budget, inside_only=self.inside_only)

def main():
    value = input("最多花多少元？").strip()
    if not value.isdecimal():
        print("预算请填非负整数")
        return
    inside = input("只看室内？y/n ").strip().lower()
    if inside not in ("y", "n"):
        print("请填 y 或 n")
        return
    preference = Preference(int(value), inside == "y")
    try:
        rows = load_events()
    except (OSError, ValueError) as error:
        print("请检查 events.json 的位置和内容。", error)
        return
    chosen = preference.apply(rows)
    for row in chosen:
        print(f"{row['title']} · {row['price']} 元")
    print(f"共 {len(chosen)} 场")

if __name__ == "__main__":
    main()
