var sizeInput = document.getElementById("size-input");
var peopleInput = document.getElementById("people-input");
var risk = document.getElementById("risk-live");

if (sizeInput && peopleInput && risk) {
  function updateRisk() {
    risk.textContent = Number(sizeInput.value || 0) * Number(peopleInput.value || 0);
  }
  sizeInput.addEventListener("input", updateRisk);
  peopleInput.addEventListener("input", updateRisk);
  updateRisk();
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить опасную точку?")) {
      event.preventDefault();
    }
  });
});
