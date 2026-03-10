"""ルーレットロジック（少人数モード・通常モードの2方式）"""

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


def _assign_members(
    task_id: int,
    count: int,
    available: list[int],
    weights: dict[tuple[int, int], float],
    results: dict[int, list[int]],
) -> None:
    """指定人数をタスクに割り当て、availableから除外する"""
    if count <= 0 or not available:
        if task_id not in results:
            results[task_id] = []
        return

    candidate_weights = [weights.get((m, task_id), 1.0) for m in available]
    pick_count = min(count, len(available))
    chosen = _weighted_sample(available, candidate_weights, pick_count)

    if task_id in results:
        results[task_id].extend(chosen)
    else:
        results[task_id] = chosen

    for m in chosen:
        available.remove(m)


def run_roulette(
    conn: sqlite3.Connection,
    member_ids: list[int],
    tasks: list[dict],
) -> list[dict]:
    """
    ルーレットを実行する。

    ■ 少人数モード（15人以下）:
      1パス目: 各タスクにmin_headcount人ずつ割り当て（優先度順）
      2パス目: headcountまで追加（優先度順）
      → 全タスクに最低1人ずつ配置することを優先

    ■ 通常モード（16人以上）:
      1パス目: 各タスクにheadcount人ずつ割り当て（優先度順）
      2パス目: max_headcount > headcountのタスクに追加
      3パス目: オーバーフロータスク（サポート係）に残り全員

    tasks: [{"id": int, "headcount": int, "max_headcount": int|None,
             "min_headcount": int, "priority": int, "is_overflow": int,
             "upgrade_priority": int|None}, ...]
    戻り値: [{"task_id": int, "member_ids": [int, ...]}]
    """
    task_ids = [t["id"] for t in tasks]
    weights = _get_weights(conn, member_ids, task_ids)
    available = list(member_ids)
    results: dict[int, list[int]] = {}
    member_count = len(member_ids)

    # 通常タスクとオーバーフロータスクを分離
    normal_tasks = [t for t in tasks if not t.get("is_overflow")]
    overflow_tasks = [t for t in tasks if t.get("is_overflow")]

    # 優先度順にソート
    normal_tasks.sort(key=lambda t: t["priority"])

    if member_count >= 16:
        # === 通常モード（16人以上）===

        # 1パス目: 各タスクにheadcount人を割り当て
        for task in normal_tasks:
            _assign_members(task["id"], task["headcount"], available, weights, results)

        # 2パス目: max_headcount > headcountのタスクに追加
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
            need_more = task["max_headcount"] - len(results[task["id"]])
            _assign_members(task["id"], need_more, available, weights, results)

    else:
        # === 少人数モード（15人以下）===

        # 1パス目: 各タスクにmin_headcount人を割り当て（優先度順）
        for task in normal_tasks:
            min_needed = task.get("min_headcount", 1)
            _assign_members(task["id"], min_needed, available, weights, results)

        # 2パス目: headcountまで追加（優先度順）
        for task in normal_tasks:
            if not available:
                break
            current = len(results.get(task["id"], []))
            need_more = task["headcount"] - current
            if need_more > 0:
                _assign_members(task["id"], need_more, available, weights, results)

    # === サポート係に残り全員 ===
    for task in overflow_tasks:
        results[task["id"]] = list(available)
        available = []

    return [{"task_id": tid, "member_ids": mids} for tid, mids in results.items()]
