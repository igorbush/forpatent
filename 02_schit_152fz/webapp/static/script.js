var input = document.getElementById("text-input");
var counter = document.getElementById("char-count");

if (input && counter) {
  function updateCount() {
    counter.textContent = input.value.length;
  }
  input.addEventListener("input", updateCount);
  updateCount();
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить запись истории?")) {
      event.preventDefault();
    }
  });
});
