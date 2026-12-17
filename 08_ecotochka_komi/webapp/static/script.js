var district = document.getElementById("district-input");

if (district) {
  district.addEventListener("change", function () {
    district.form.submit();
  });
}

document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить точку?")) {
      event.preventDefault();
    }
  });
});
