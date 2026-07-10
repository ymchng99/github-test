(function () {
  const groupSelect = document.getElementById("group-select");
  const historyList = document.getElementById("history-list");
  const emptyMsg = document.getElementById("empty-msg");
  const detailCard = document.getElementById("detail-card");
  const detailBody = document.getElementById("detail-body");
  const detailTotal = document.getElementById("detail-total");
  const redownloadBtn = document.getElementById("redownload-btn");

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }

  async function loadHistory(groupId) {
    detailCard.style.display = "none";
    historyList.innerHTML = "";
    if (!groupId) {
      emptyMsg.style.display = "none";
      return;
    }
    const res = await fetch(`/api/groups/${groupId}/requests`);
    const rows = await res.json();
    if (rows.length === 0) {
      emptyMsg.style.display = "block";
      return;
    }
    emptyMsg.style.display = "none";
    rows.forEach((r) => {
      const div = document.createElement("div");
      div.className = "history-item";
      div.innerHTML = `
        <div>
          <div>${formatDate(r.created_at)}</div>
          <div class="meta">${escapeHtml(r.item_summary)} (${r.item_count}개 품목)</div>
        </div>
        <div><b>${formatWon(r.total_amount)}</b></div>
      `;
      div.addEventListener("click", () => showDetail(r.id));
      historyList.appendChild(div);
    });
  }

  async function showDetail(requestId) {
    const res = await fetch(`/api/requests/${requestId}`);
    const data = await res.json();
    detailBody.innerHTML = "";
    data.items.forEach((it) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${it.seq}</td>
        <td>${escapeHtml(it.name)}</td>
        <td>${escapeHtml(it.spec)}</td>
        <td class="num">${it.qty}</td>
        <td class="num">${formatWon(it.unit_price)}</td>
        <td class="num">${formatWon(it.amount)}</td>
        <td>${escapeHtml(it.link)}</td>
        <td>${escapeHtml(it.note)}</td>
      `;
      detailBody.appendChild(tr);
    });
    detailTotal.textContent = formatWon(data.total_amount);
    redownloadBtn.href = `/requests/${requestId}/download`;
    detailCard.style.display = "block";
    detailCard.scrollIntoView({ behavior: "smooth" });
  }

  groupSelect.addEventListener("change", () => loadHistory(groupSelect.value));
})();
