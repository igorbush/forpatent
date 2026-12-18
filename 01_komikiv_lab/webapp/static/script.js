document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить слово из тетради?")) {
      event.preventDefault();
    }
  });
});

var startButton = document.getElementById("sprint-start");

if (startButton && window.trainingData && window.trainingData.length) {
  var intro = document.getElementById("sprint-intro");
  var game = document.getElementById("sprint-game");
  var resultBox = document.getElementById("sprint-result");
  var wordBox = document.getElementById("sprint-word");
  var timerBox = document.getElementById("sprint-timer");
  var scoreBox = document.getElementById("sprint-score");
  var doneBox = document.getElementById("sprint-done");
  var bar = document.getElementById("sprint-bar");
  var knowButton = document.getElementById("sprint-know");
  var repeatButton = document.getElementById("sprint-repeat");
  var words = window.trainingData;
  var index = 0;
  var score = 0;
  var seconds = 60;
  var timerId = null;

  function showWord() {
    if (index >= words.length) {
      finishSprint();
      return;
    }
    wordBox.textContent = words[index].komi;
    doneBox.textContent = index;
    bar.style.width = Math.round(index * 100 / words.length) + "%";
  }

  function finishSprint() {
    if (timerId) {
      clearInterval(timerId);
      timerId = null;
    }
    game.style.display = "none";
    intro.style.display = "block";
    resultBox.style.display = "block";
    resultBox.textContent = "Забег завершён: пройдено " + index + " из " + words.length + ", отмечено как «знаю»: " + score + ". Обновите страницу, чтобы увидеть новый прогресс.";
  }

  function answer(known) {
    var word = words[index];
    if (known) {
      score = score + 1;
      fetch("/learn/" + word.id, { method: "POST" });
    } else {
      fetch("/forget/" + word.id, { method: "POST" });
    }
    scoreBox.textContent = score;
    index = index + 1;
    showWord();
  }

  startButton.addEventListener("click", function () {
    index = 0;
    score = 0;
    seconds = 60;
    scoreBox.textContent = "0";
    timerBox.textContent = "60";
    resultBox.style.display = "none";
    intro.style.display = "none";
    game.style.display = "block";
    showWord();
    timerId = setInterval(function () {
      seconds = seconds - 1;
      timerBox.textContent = seconds;
      if (seconds <= 0) {
        finishSprint();
      }
    }, 1000);
  });

  knowButton.addEventListener("click", function () {
    answer(true);
  });

  repeatButton.addEventListener("click", function () {
    answer(false);
  });
}
