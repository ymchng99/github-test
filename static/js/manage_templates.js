(function () {
  const errorBox = document.getElementById("error-box");
  const uploadBtn = document.getElementById("upload-btn");
  const nameInput = document.getElementById("template-name");
  const fileInput = document.getElementById("template-file");
  const list = document.getElementById("template-list");

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.add("show");
  }
  function clearError() {
    errorBox.textContent = "";
    errorBox.classList.remove("show");
  }

  uploadBtn.addEventListener("click", async () => {
    clearError();
    const file = fileInput.files[0];
    if (!file) {
      showError("파일을 선택해주세요.");
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    formData.append("name", nameInput.value.trim());

    uploadBtn.disabled = true;
    try {
      const res = await fetch("/api/templates", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        showError(data.error || "업로드 중 오류가 발생했습니다.");
        return;
      }
      location.reload();
    } catch (e) {
      showError("네트워크 오류가 발생했습니다.");
    } finally {
      uploadBtn.disabled = false;
    }
  });

  list.addEventListener("click", async (e) => {
    if (!e.target.classList.contains("delete-btn")) return;
    if (e.target.disabled) return;
    if (!confirm("이 양식을 삭제할까요?")) return;
    const id = e.target.dataset.id;
    const res = await fetch(`/api/templates/${id}`, { method: "DELETE" });
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "삭제 중 오류가 발생했습니다.");
      return;
    }
    location.reload();
  });
})();
