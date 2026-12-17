var password = document.getElementById("password-input");
var bar = document.getElementById("password-bar");
var live = document.getElementById("password-live");

if (password && bar && live) {
  function updatePassword() {
    var value = password.value;
    var score = 0;
    if (value.length >= 8) {
      score = score + 1;
    }
    if (value.length >= 12) {
      score = score + 1;
    }
    if (/\d/.test(value)) {
      score = score + 1;
    }
    if (/[A-ZА-ЯЁ]/.test(value)) {
      score = score + 1;
    }
    if (/[^A-Za-zА-Яа-яЁё0-9]/.test(value)) {
      score = score + 1;
    }
    live.textContent = score + " из 5";
    bar.style.width = score * 20 + "%";
  }
  password.addEventListener("input", updatePassword);
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить запись?")) {
      event.preventDefault();
    }
  });
});
