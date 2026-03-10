"""ルーレットロジック（優先度ベースの割り当て）"""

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
) -> list[dict]:
    """
    ルーレットを実行する。

    1パス目: 各タスクにheadcount人ずつ割り当て（優先度順）
    2パス目: max_headcount > headcountのタスクに余った人を追加
    3パス目: オーバーフロータスク（サポート係）に残り全員を割り当て

    tasks: [{"id": int, "headcount": int, "max_headcount": int|None,
             "priority": int, "is_overflow": int, "upgrade_priority": int|None}, ...]
    戻り値: [{"task_id": int, "member_ids": [int, ...]}]
    """
    task_ids = [t["id"] for t in tasks]
    weights = _get_weights(conn, member_ids, task_ids)
    available = list(member_ids)
    results: dict[int, list[int]] = {}

    # 通常タスクとオーバーフロータスクを分離
    normal_tasks = [t for t in tasks if not t.get("is_overflow")]
    overflow_tasks = [t for t in tasks if t.get("is_overflow")]

    # 優先度順にソート
    normal_tasks.sort(key=lambda t: t["priority"])

    # === 1パス目: 各タスクにheadcount人を割り当て ===
    for task in normal_tasks:
        task_id = task["id"]
        needed = task["headcount"]

        if not available or needed <= 0:
            results[task_id] = []
            continue

        candidate_weights = [weights.get((m, task_id), 1.0) for m in available]
        pick_count = min(needed, len(available))
        chosen = _weighted_sample(available, candidate_weights, pick_count)
        results[task_id] = chosen
        for m in chosen:
            available.remove(m)

    # === 2パス目: max_headcount > headcountのタスクに追加 ===
    upgradable = [
        t for t in normal_tasks
        if t.get("max_headcount") is not None
        and t["max_headcount"] > t["headcount"]
        and len(results.get(t["id"], [])) < t["max_headcount"]
    ]
    upgradable.sort(key=lambda t: t.get("upgrade_priority") or 999)

    for task in upgradable:
        if not available:
            break
        task_id = task["id"]
        current = results[task_id]
        need_more = task["max_headcount"] - len(current)
        if need_more <= 0:
            continue

        candidate_weights = [weights.get((m, task_id), 1.0) for m in available]
        pick_count = min(need_more, len(available))
        chosen = _weighted_sample(available, candidate_weights, pick_count)
        current.extend(chosen)
        for m in chosen:
            available.remove(m)

    # === 3パス目: オーバーフロータスク（サポート係）に残り全員 ===
    for task in overflow_tasks:
        task_id = task["id"]
        results[task_id] = list(available)
        available = []

    return [{"task_id": tid, "member_ids": mids} for tid, mids in results.items()]
