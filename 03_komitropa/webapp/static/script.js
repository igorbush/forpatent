var form = document.getElementById("route-form");
var start = document.getElementById("start-select");
var finish = document.getElementById("finish-select");
var warning = document.getElementById("route-warning");

if (form && start && finish && warning) {
  form.addEventListener("submit", function (event) {
    if (start.value === finish.value) {
      warning.textContent = "Начальная и конечная точки совпадают.";
      event.preventDefault();
    }
  });
}

document.querySelectorAll(".delete-form").forEach(function (item) {
  item.addEventListener("submit", function (event) {
    if (!confirm("Удалить запись?")) {
      event.preventDefault();
    }
  });
});
