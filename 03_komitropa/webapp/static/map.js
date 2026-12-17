if (typeof L !== "undefined") {
  var map = L.map("map").setView([63.5, 54], 5);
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

  window.placesData.forEach(function (place) {
    L.marker([place.lat, place.lon]).addTo(map).bindPopup(place.name + "<br>" + place.kind);
  });

  if (window.routePath && window.routePath.length > 1) {
    L.polyline(window.routePath, { color: "red", weight: 5 }).addTo(map);
  }
}
