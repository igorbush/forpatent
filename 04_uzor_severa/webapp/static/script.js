var select = document.getElementById("symbol-select");
var preview = document.getElementById("preview");

if (select && preview) {
  function redraw() {
    var option = select.options[select.selectedIndex];
    var picture = option.dataset.picture;
    var lines = [];
    for (var row = 0; row < 5; row++) {
      var line = picture + picture + " ";
      for (var col = 0; col < 8; col++) {
        if ((row + col) % 2 === 0) {
          line = line + picture + "≋";
        } else {
          line = line + "≋" + picture;
        }
      }
      lines.push(line + " " + picture + picture);
    }
    preview.textContent = lines.join("\n");
  }
  select.addEventListener("change", redraw);
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить сохранённый узор?")) {
      event.preventDefault();
    }
  });
});
