def select_events(rows, budget, *, inside_only=False):
    """按预算和室内偏好筛选，保留原顺序。"""
    result = []
    for row in rows:
        if row["price"] > budget:
            continue
        if inside_only and not row["indoors"]:
            continue
        result.append(row)
    return result
