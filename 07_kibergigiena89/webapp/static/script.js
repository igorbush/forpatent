var password = document.getElementById("password-input");
var bar = document.getElementById("password-bar");
var live = document.getElementById("password-live");
var level = document.getElementById("password-level");
var estimateBox = document.getElementById("brute-estimate");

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
    if (estimateBox) {
      if (value.length === 0) {
        estimateBox.textContent = "—";
      } else {
        var charset = 0;
        if (/[a-z]/.test(value)) {
          charset = charset + 26;
        }
        if (/[A-Z]/.test(value)) {
          charset = charset + 26;
        }
        if (/[а-яё]/.test(value)) {
          charset = charset + 33;
        }
        if (/[А-ЯЁ]/.test(value)) {
          charset = charset + 33;
        }
        if (/\d/.test(value)) {
          charset = charset + 10;
        }
        if (/[^A-Za-zА-Яа-яЁё0-9]/.test(value)) {
          charset = charset + 33;
        }
        var seconds = Math.pow(charset, value.length) / 10000000000;
        var text = "";
        if (seconds < 1) {
          text = "меньше секунды";
        } else if (seconds < 60) {
          text = Math.round(seconds) + " сек";
        } else if (seconds < 3600) {
          text = Math.round(seconds / 60) + " мин";
        } else if (seconds < 86400) {
          text = Math.round(seconds / 3600) + " ч";
        } else if (seconds < 31536000) {
          text = Math.round(seconds / 86400) + " дн";
        } else {
          text = (seconds / 31536000).toExponential(1) + " лет";
        }
        estimateBox.textContent = text;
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
