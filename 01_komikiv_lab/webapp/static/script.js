document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Удалить слово из тетради?")) {
      event.preventDefault();
    }
  });
});
