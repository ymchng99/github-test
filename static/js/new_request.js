(function () {
  const totalSteps = 4;
  let currentStep = 1;
  let itemCounter = 0;

  const stepPanels = document.querySelectorAll(".step-panel");
  const stepDots = document.querySelectorAll(".step-dot");
  const prevBtn = document.getElementById("prev-btn");
  const nextBtn = document.getElementById("next-btn");
  const downloadBtn = document.getElementById("download-btn");
  const errorBox = document.getElementById("error-box");

  const groupSelect = document.getElementById("group-select");
  const newGroupField = document.getElementById("new-group-field");
  const newGroupName = document.getElementById("new-group-name");

  const itemCardsEl = document.getElementById("item-cards");
  const addItemBtn = document.getElementById("add-item-btn");
  const runningTotalEl = document.getElementById("running-total");

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.add("show");
  }
  function clearError() {
    errorBox.textContent = "";
    errorBox.classList.remove("show");
  }

  groupSelect.addEventListener("change", () => {
    newGroupField.style.display = groupSelect.value === "__new__" ? "block" : "none";
  });

  function createItemCard() {
    itemCounter += 1;
    const card = document.createElement("div");
    card.className = "item-card";
    card.dataset.itemId = itemCounter;
    card.innerHTML = `
      <button type="button" class="remove-btn">삭제</button>
      <div class="item-title">품목 ${itemCounter}</div>
      <div class="item-grid">
        <div class="field full">
          <label>물건명 *</label>
          <input type="text" class="f-name" placeholder="예: 니트릴 장갑">
        </div>
        <div class="field">
          <label>규격</label>
          <input type="text" class="f-spec" placeholder="예: L 사이즈">
        </div>
        <div class="field">
          <label>수량 *</label>
          <input type="number" class="f-qty" min="0" value="1">
        </div>
        <div class="field">
          <label>단가 (원) *</label>
          <input type="number" class="f-price" min="0" value="0">
        </div>
        <div class="field full">
          <label>구매 링크 (참고사이트)</label>
          <input type="url" class="f-link" placeholder="https://...">
        </div>
        <div class="field full">
          <label>비고 (구매 옵션 / 배송비 또는 무료배송 여부)</label>
          <input type="text" class="f-note" placeholder="예: 옵션 - 파란색, 배송비 3000원">
        </div>
      </div>
      <div class="item-amount">금액: <b class="amount-value">0원</b></div>
    `;

    const qtyInput = card.querySelector(".f-qty");
    const priceInput = card.querySelector(".f-price");
    const amountValue = card.querySelector(".amount-value");

    function updateAmount() {
      const qty = Number(qtyInput.value) || 0;
      const price = Number(priceInput.value) || 0;
      amountValue.textContent = formatWon(qty * price);
      updateRunningTotal();
    }

    qtyInput.addEventListener("input", updateAmount);
    priceInput.addEventListener("input", updateAmount);

    card.querySelector(".remove-btn").addEventListener("click", () => {
      card.remove();
      renumberCards();
      updateRunningTotal();
    });

    itemCardsEl.appendChild(card);
    updateAmount();
  }

  function renumberCards() {
    const cards = itemCardsEl.querySelectorAll(".item-card");
    cards.forEach((card, idx) => {
      card.querySelector(".item-title").textContent = `품목 ${idx + 1}`;
    });
  }

  function collectItems() {
    const cards = itemCardsEl.querySelectorAll(".item-card");
    const items = [];
    cards.forEach((card) => {
      const name = card.querySelector(".f-name").value.trim();
      if (!name) return;
      items.push({
        name: name,
        spec: card.querySelector(".f-spec").value.trim(),
        qty: Number(card.querySelector(".f-qty").value) || 0,
        unit_price: Number(card.querySelector(".f-price").value) || 0,
        link: card.querySelector(".f-link").value.trim(),
        note: card.querySelector(".f-note").value.trim(),
      });
    });
    return items;
  }

  function updateRunningTotal() {
    const items = collectItems();
    const total = items.reduce((sum, it) => sum + it.qty * it.unit_price, 0);
    runningTotalEl.textContent = formatWon(total);
  }

  addItemBtn.addEventListener("click", createItemCard);

  function getGroupName() {
    if (groupSelect.value === "__new__") {
      return newGroupName.value.trim();
    }
    return groupSelect.value;
  }

  function validateStep(step) {
    clearError();
    if (step === 2) {
      if (!getGroupName()) {
        showError("조를 선택하거나 새 조 이름을 입력해주세요.");
        return false;
      }
    }
    if (step === 3) {
      const items = collectItems();
      if (items.length === 0) {
        showError("품목을 1개 이상 입력해주세요.");
        return false;
      }
      for (const it of items) {
        if (it.qty <= 0) {
          showError("모든 품목의 수량은 1 이상이어야 합니다.");
          return false;
        }
      }
    }
    return true;
  }

  function renderPreview() {
    const items = collectItems();
    const tbody = document.getElementById("preview-body");
    tbody.innerHTML = "";
    let total = 0;
    items.forEach((it, idx) => {
      const amount = it.qty * it.unit_price;
      total += amount;
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${idx + 1}</td>
        <td>${escapeHtml(it.name)}</td>
        <td>${escapeHtml(it.spec)}</td>
        <td class="num">${it.qty}</td>
        <td class="num">${formatWon(it.unit_price)}</td>
        <td class="num">${formatWon(amount)}</td>
        <td>${escapeHtml(it.link)}</td>
        <td>${escapeHtml(it.note)}</td>
      `;
      tbody.appendChild(tr);
    });
    document.getElementById("preview-total").textContent = formatWon(total);
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }

  function goToStep(step) {
    currentStep = step;
    stepPanels.forEach((panel) => {
      panel.classList.toggle("active", Number(panel.dataset.step) === step);
    });
    stepDots.forEach((dot) => {
      const dotStep = Number(dot.dataset.dot);
      dot.classList.toggle("active", dotStep === step);
      dot.classList.toggle("done", dotStep < step);
    });
    prevBtn.style.display = step === 1 ? "none" : "inline-block";
    nextBtn.style.display = step === totalSteps ? "none" : "inline-block";
    downloadBtn.style.display = step === totalSteps ? "inline-block" : "none";
    if (step === totalSteps) renderPreview();
    clearError();
  }

  prevBtn.addEventListener("click", () => {
    if (currentStep > 1) goToStep(currentStep - 1);
  });

  nextBtn.addEventListener("click", () => {
    if (!validateStep(currentStep)) return;
    if (currentStep < totalSteps) goToStep(currentStep + 1);
  });

  downloadBtn.addEventListener("click", async () => {
    if (!validateStep(3)) return;
    downloadBtn.disabled = true;
    downloadBtn.textContent = "생성 중...";
    try {
      const payload = {
        template_id: Number(document.getElementById("template-select").value),
        group_name: getGroupName(),
        items: collectItems(),
      };
      const res = await fetch("/api/requests", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showError(data.error || "생성 중 오류가 발생했습니다.");
        return;
      }
      window.location.href = data.download_url;
    } catch (e) {
      showError("네트워크 오류가 발생했습니다.");
    } finally {
      downloadBtn.disabled = false;
      downloadBtn.textContent = "엑셀 다운로드";
    }
  });

  createItemCard();
  goToStep(1);
})();
