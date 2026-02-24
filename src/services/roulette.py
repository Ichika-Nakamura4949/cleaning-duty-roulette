"""ルーレットロジック（2パス方式の割り当て）"""

import random
import sqlite3


def _get_weights(
    conn: sqlite3.Connection,
    member_ids: list[int],
    task_ids: list[int],
) -> dict[tuple[int, int], float]:
    """直近5回の履歴から、各(メンバー, タスク)ペアの重みを計算する"""
    weights: dict[tuple[int, int], float] = {}

    for member_id in member_ids:
        for task_id in task_ids:
            weights[(member_id, task_id)] = 1.0

    placeholders_m = ",".join("?" for _ in member_ids)
    placeholders_t = ",".join("?" for _ in task_ids)
    rows = conn.execute(
        f"""
        SELECT ad.member_id, ad.task_id, COUNT(*) as cnt
        FROM assignment_details ad
        JOIN assignments a ON a.id = ad.assignment_id
        WHERE ad.member_id IN ({placeholders_m})
          AND ad.task_id IN ({placeholders_t})
          AND a.id IN (
              SELECT id FROM assignments ORDER BY date DESC LIMIT 5
          )
        GROUP BY ad.member_id, ad.task_id
        """,
        [*member_ids, *task_ids],
    ).fetchall()

    for row in rows:
        key = (row["member_id"], row["task_id"])
        if key in weights:
            weights[key] = max(0.1, 1.0 - row["cnt"] * 0.15)

    return weights


def _weighted_sample(
    candidates: list[int],
    weights: list[float],
    k: int,
) -> list[int]:
    """重み付きでk人をサンプリングする（重複なし）"""
    if len(candidates) <= k:
        return list(candidates)

    selected: list[int] = []
    remaining = list(zip(candidates, weights))

    for _ in range(k):
        if not remaining:
            break
        ids, ws = zip(*remaining)
        chosen = random.choices(list(ids), weights=list(ws), k=1)[0]
        selected.append(chosen)
        remaining = [(i, w) for i, w in remaining if i != chosen]

    return selected


def run_roulette(
    conn: sqlite3.Connection,
    member_ids: list[int],
    tasks: list[dict],
    is_biweekly: bool = False,
) -> list[dict]:
    """
    ルーレットを実行する（2パス方式）。

    通常日:
      1パス目: 各タスクに1人ずつ割り当て
      2パス目: normal_upgrade_priority順に1人→2人に増やす

    2週間タスク該当日:
      1パス目: 最小人数で割り当て（毎日タスク=1人、2週間タスク=headcount人）
      2パス目: upgrade_priority順に1人→2人に増やす

    tasks: [{"id": int, "frequency": str, "headcount": int, "priority": int,
             "upgrade_priority": int|None, "normal_upgrade_priority": int|None}, ...]
    戻り値: [{"task_id": int, "member_ids": [int, ...]}]
    """
    task_ids = [t["id"] for t in tasks]
    weights = _get_weights(conn, member_ids, task_ids)
    available = list(member_ids)
    results: dict[int, list[int]] = {}

    # === 1パス目: 最小人数で割り当て ===
    if is_biweekly:
        sorted_tasks = sorted(tasks, key=lambda t: t["priority"])
    else:
        sorted_tasks = list(tasks)

    for task in sorted_tasks:
        task_id = task["id"]

        if is_biweekly:
            # 2週間日: 毎日タスクは1人、2週間タスクはheadcount
            min_needed = 1 if task["frequency"] == "daily" else task["headcount"]
        else:
            # 通常日: 全タスク1人
            min_needed = 1

        if not available:
            results[task_id] = []
            continue

        candidate_weights = [weights.get((m, task_id), 1.0) for m in available]
        pick_count = min(min_needed, len(available))
        chosen = _weighted_sample(available, candidate_weights, pick_count)
        results[task_id] = chosen
        for m in chosen:
            available.remove(m)

    # === 2パス目: 余った人を追加 ===
    if is_biweekly:
        upgrade_key = "upgrade_priority"
    else:
        upgrade_key = "normal_upgrade_priority"

    upgradable = [
        t for t in tasks
        if t.get(upgrade_key) is not None and len(results.get(t["id"], [])) < t["headcount"]
    ]
    upgradable.sort(key=lambda t: t[upgrade_key])

    for task in upgradable:
        if not available:
            break
        task_id = task["id"]
        current = results[task_id]
        need_more = task["headcount"] - len(current)
        if need_more <= 0:
            continue

        candidate_weights = [weights.get((m, task_id), 1.0) for m in available]
        pick_count = min(need_more, len(available))
        chosen = _weighted_sample(available, candidate_weights, pick_count)
        current.extend(chosen)
        for m in chosen:
            available.remove(m)

    return [{"task_id": tid, "member_ids": mids} for tid, mids in results.items()]
