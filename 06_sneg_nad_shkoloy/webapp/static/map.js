if (typeof L !== "undefined" && window.hazardsData && window.hazardsData.length) {
  var first = window.hazardsData[0];
  var map = L.map("map").setView([first.lat, first.lon], 15);
  var tileErrors = 0;
  var mapWarning = document.getElementById("map-warning");
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "OpenStreetMap"
  }).on("tileerror", function () {
    tileErrors = tileErrors + 1;
    if (tileErrors > 5 && mapWarning) {
      mapWarning.style.display = "block";
    }
  }).addTo(map);

  window.hazardsData.forEach(function (item) {
    L.marker([item.lat, item.lon])
      .addTo(map)
      .bindPopup(item.name + "<br>Риск: " + item.risk + "<br>Статус: " + item.status);
  });
}
