/** ルーレット実行・スロットマシン風アニメーション */

function selectAll(checked) {
    document.querySelectorAll('#member-list input[type="checkbox"]').forEach(cb => {
        cb.checked = checked;
    });
}

/**
 * スロットアニメーション: 名前がシャッフルされて止まる
 * @param {HTMLElement} cell - 表示先のtdセル
 * @param {string} finalText - 最終的に表示するテキスト
 * @param {string[]} pool - シャッフル用の名前プール
 * @param {number} duration - アニメーション時間(ms)
 * @returns {Promise}
 */
function slotAnimation(cell, finalText, pool, duration) {
    return new Promise(resolve => {
        const startTime = Date.now();
        cell.classList.add("slot-spinning");

        function tick() {
            const elapsed = Date.now() - startTime;
            const progress = Math.min(elapsed / duration, 1);

            if (progress < 1) {
                // 徐々に遅くなるインターバル: 最初は速く、後半は遅く
                const randomName = pool[Math.floor(Math.random() * pool.length)];
                cell.textContent = randomName;

                const delay = 50 + progress * 200;
                setTimeout(tick, delay);
            } else {
                // 最終結果を表示
                cell.textContent = finalText;
                cell.classList.remove("slot-spinning");
                cell.classList.add("slot-stopped");
                resolve();
            }
        }
        tick();
    });
}

async function startRoulette() {
    const btn = document.getElementById("roulette-btn");
    const resultSection = document.getElementById("result-section");
    const resultBody = document.getElementById("result-body");

    // 選択中のメンバーIDと名前を取得
    const checkedBoxes = document.querySelectorAll('#member-list input[type="checkbox"]:checked');
    const memberIds = Array.from(checkedBoxes).map(cb => Number(cb.value));
    const memberNames = Array.from(checkedBoxes).map(cb => {
        const span = cb.closest("label").querySelector("span");
        return span ? span.textContent.trim() : "???";
    });

    if (memberIds.length === 0) {
        alert("参加者を1人以上選択してください");
        return;
    }

    // タスクIDを取得
    const taskEls = document.querySelectorAll("#task-list [data-task-id]");
    const taskIds = Array.from(taskEls).map(el => Number(el.dataset.taskId));

    if (taskIds.length === 0) {
        alert("タスクがありません");
        return;
    }

    // 雨の日フラグ
    const isRainy = document.getElementById("rainy-toggle").checked;

    // ボタン無効化
    btn.disabled = true;
    btn.textContent = "抽選中...";

    // 結果セクションを表示、テーブルをリセット
    resultSection.classList.remove("hidden");
    resultBody.innerHTML = "";

    // タスク名を事前にテーブルに配置
    const taskNames = Array.from(taskEls).map(el => {
        return el.querySelector(".font-medium").textContent.trim();
    });

    try {
        // API呼び出し
        const fetchPromise = fetch("/api/roulette", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ member_ids: memberIds, task_ids: taskIds, is_rainy: isRainy }),
        });

        // テーブル行を作成（担当者は「???」で開始）
        const rows = [];
        for (let i = 0; i < taskIds.length; i++) {
            const row = document.createElement("tr");
            row.className = "border-b";
            row.innerHTML = `
                <td class="py-3 px-3 font-medium">${taskNames[i]}</td>
                <td class="py-3 px-3 slot-cell text-gray-400">???</td>
            `;
            resultBody.appendChild(row);
            rows.push(row);
        }

        // API結果を待つ
        const res = await fetchPromise;
        if (!res.ok) {
            const err = await res.json();
            alert(err.detail || "エラーが発生しました");
            resultSection.classList.add("hidden");
            return;
        }
        const data = await res.json();

        // 結果をタスクID→メンバー名のマップに変換
        const resultMap = {};
        for (const item of data.results) {
            resultMap[item.task.id] = item.members.map(m => m.name).join(" ・ ");
        }

        // 名前プール（シャッフル用）
        const namePool = memberNames.length > 0 ? memberNames : ["???"];

        // 各行を順番にスロットアニメーションで止める
        for (let i = 0; i < rows.length; i++) {
            const cell = rows[i].querySelector(".slot-cell");
            const taskId = taskIds[i];
            const finalName = resultMap[taskId] || "- なし -";

            // アニメーション時間: 1行目は0.6秒、以降少しずつ長く
            const duration = 600 + (i * 100);
            cell.classList.remove("text-gray-400");

            await slotAnimation(cell, finalName, namePool, duration);

            // 確定した行をハイライト
            rows[i].classList.add("result-confirmed");

            // 行間に少し間を空ける
            await new Promise(r => setTimeout(r, 150));
        }

    } catch (e) {
        console.error("ルーレットエラー:", e);
        alert("エラーが発生しました: " + e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = "ルーレット開始";
    }
}
