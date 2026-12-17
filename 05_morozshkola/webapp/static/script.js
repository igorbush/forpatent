var temp = document.getElementById("temp-input");
var wind = document.getElementById("wind-input");
var feels = document.getElementById("feels-live");
var feelsBig = document.getElementById("feels-big");

function updateFeels() {
  var value = Math.round(Number(temp.value || 0) - Number(wind.value || 0) * 0.3);
  feels.textContent = value;
  feelsBig.textContent = value + "°";
}

temp.addEventListener("input", updateFeels);
wind.addEventListener("input", updateFeels);
updateFeels();

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить проверку из истории?")) {
      event.preventDefault();
    }
  });
});
