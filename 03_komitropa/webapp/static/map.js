if (typeof L !== "undefined") {
  var map = L.map("map").setView([63.5, 54], 5);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "OpenStreetMap"
  }).addTo(map);

  window.placesData.forEach(function (place) {
    L.marker([place.lat, place.lon]).addTo(map).bindPopup(place.name + "<br>" + place.kind);
  });

  if (window.routePath && window.routePath.length > 1) {
    L.polyline(window.routePath, { color: "red", weight: 5 }).addTo(map);
  }
}
