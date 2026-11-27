// Mapa pequeno com o local da ocorrência (RF005).
(function () {
  "use strict";
  var caixa = document.getElementById("mapa-detalhe");
  var dados = JSON.parse(document.getElementById("dados-mapa").textContent);
  try {
    if (typeof L === "undefined") throw new Error("Leaflet indisponível");
    var mapa = L.map(caixa, { scrollWheelZoom: false }).setView(dados.ponto, dados.zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© colaboradores do OpenStreetMap" }).addTo(mapa);
    L.marker(dados.ponto, { title: "Local da ocorrência" }).addTo(mapa);
  } catch (erro) {
    caixa.classList.add("sem-mapa");
  }
})();
