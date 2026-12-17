var color = document.getElementById("color-select");
var season = document.getElementById("season-select");
var place = document.getElementById("place-select");
var counter = document.getElementById("count-live");
var cards = document.querySelectorAll(".plant-card");

function applyFilter() {
  var visible = 0;
  cards.forEach(function (card) {
    var ok = true;
    if (color.value && card.dataset.color !== color.value) {
      ok = false;
    }
    if (season.value && card.dataset.season !== season.value) {
      ok = false;
    }
    if (place.value && card.dataset.place !== place.value) {
      ok = false;
    }
    card.style.display = ok ? "" : "none";
    if (ok) {
      visible = visible + 1;
    }
  });
  counter.textContent = visible;
}

if (color && season && place && counter) {
  color.addEventListener("change", applyFilter);
  season.addEventListener("change", applyFilter);
  place.addEventListener("change", applyFilter);
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить растение из гербария?")) {
      event.preventDefault();
    }
  });
});
