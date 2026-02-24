/** メンバー管理画面のUI */

async function loadMembers() {
    const res = await fetch("/api/members");
    const data = await res.json();
    const list = document.getElementById("members-list");

    if (data.length === 0) {
        list.innerHTML = '<p class="text-gray-500">メンバーがいません</p>';
        return;
    }

    list.innerHTML = data.map(member => `
        <div class="flex justify-between items-center p-3 border rounded" id="member-${member.id}">
            <span class="member-name font-medium">${member.name}</span>
            <div class="flex gap-2">
                <button onclick="editMember(${member.id}, '${member.name}')"
                    class="text-blue-600 hover:text-blue-800 text-sm">編集</button>
                <button onclick="deleteMember(${member.id})"
                    class="text-red-500 hover:text-red-700 text-sm">削除</button>
            </div>
        </div>
    `).join("");
}

// メンバー追加
document.getElementById("add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("member-name");
    const name = input.value.trim();
    if (!name) return;

    const res = await fetch("/api/members", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
    });

    if (!res.ok) {
        const err = await res.json();
        alert(err.detail || "エラーが発生しました");
        return;
    }

    input.value = "";
    loadMembers();
});

// メンバー編集
function editMember(id, currentName) {
    const newName = prompt("新しい名前を入力してください", currentName);
    if (!newName || newName.trim() === "" || newName === currentName) return;

    fetch("/api/members/" + id, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: newName.trim() }),
    }).then(() => loadMembers());
}

// メンバー削除
async function deleteMember(id) {
    if (!confirm("このメンバーを削除しますか？")) return;
    await fetch("/api/members/" + id, { method: "DELETE" });
    loadMembers();
}

// 初回ロード
loadMembers();
