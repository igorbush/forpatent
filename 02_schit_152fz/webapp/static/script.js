var input = document.getElementById("text-input");
var counter = document.getElementById("char-count");

if (input && counter) {
  function updateCount() {
    counter.textContent = input.value.length;
  }
  input.addEventListener("input", updateCount);
  updateCount();

  var demoButton = document.getElementById("demo-text");
  if (demoButton) {
    demoButton.addEventListener("click", function () {
      input.value = "Учебный пример: телефон +7 911 123-45-67, почта sek@school.example, дата рождения 01.02.2010, СНИЛС 112-233-445 95. Подозрительная ссылка: http://school-login.secure-click.xyz/in";
      updateCount();
    });
  }

  var clearButton = document.getElementById("clear-text");
  if (clearButton) {
    clearButton.addEventListener("click", function () {
      input.value = "";
      updateCount();
      input.focus();
    });
  }
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить запись истории?")) {
      event.preventDefault();
    }
  });
});
