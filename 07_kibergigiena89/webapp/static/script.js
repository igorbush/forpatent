var password = document.getElementById("password-input");
var bar = document.getElementById("password-bar");
var live = document.getElementById("password-live");
var level = document.getElementById("password-level");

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
    if (level) {
      if (value.length === 0) {
        level.textContent = "ещё не введён";
      } else if (score <= 1) {
        level.textContent = "слабый";
      } else if (score <= 3) {
        level.textContent = "средний";
      } else {
        level.textContent = "хороший";
      }
    }
  }
  password.addEventListener("input", updatePassword);

  var genButton = document.getElementById("gen-password");
  if (genButton) {
    genButton.addEventListener("click", function () {
      var letters = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@$%*";
      var made = "";
      for (var i = 0; i < 16; i++) {
        made = made + letters[Math.floor(Math.random() * letters.length)];
      }
      password.value = made;
      updatePassword();
    });
  }
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить запись?")) {
      event.preventDefault();
    }
  });
});
