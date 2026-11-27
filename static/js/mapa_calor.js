// Mapa de ocorrências (RF014). As células de calor chegam prontas do servidor (RS009 ²).
// Para a Central, o servidor também envia os marcadores; para o morador, não.
(function () {
  "use strict";
  var caixa = document.getElementById("mapa-calor") || document.getElementById("mapa-central");
  var config = JSON.parse(document.getElementById("dados-mapa").textContent);
  var cores = { baixa: "#FACC15", media: "#EA580C", alta: "#DC2626" };
  var rotulos = { baixa: "Baixa concentração", media: "Média concentração", alta: "Alta concentração" };
  var raio = { baixa: 110, media: 140, alta: 170 };
  var coresStatus = { REGISTRADA: "#64748B", EM_ANALISE: "#1E40AF", EM_ATENDIMENTO: "#B45309", ENCERRADA: "#166534" };

  function texto(tag, conteudo, estilo) {
    var el = document.createElement(tag); el.textContent = conteudo; if (estilo) el.style.cssText = estilo; return el;
  }

  try {
    if (typeof L === "undefined") throw new Error("Leaflet indisponível");
    var mapa = L.map(caixa).setView(config.centro, config.zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, attribution: "© colaboradores do OpenStreetMap"
    }).addTo(mapa);
    var camadaCalor = L.layerGroup().addTo(mapa);
    var camadaMarcadores = L.layerGroup().addTo(mapa);

    fetch(caixa.dataset.url, { credentials: "same-origin", headers: { "Accept": "application/json" } })
      .then(function (r) { if (!r.ok) throw new Error("falha"); return r.json(); })
      .then(function (dados) {
        var limites = [];
        dados.calor.forEach(function (c) {
          [1, 0.6, 0.3].forEach(function (escala, i) {
            L.circle([c.lat, c.lng], {
              radius: raio[c.nivel] * escala, stroke: false, fillColor: cores[c.nivel], fillOpacity: 0.18 + i * 0.12,
              interactive: i === 2 || escala === 1
            }).bindPopup(function () {
              var div = document.createElement("div");
              div.append(texto("strong", rotulos[c.nivel]), document.createElement("br"),
                texto("span", c.quantidade + (c.quantidade === 1 ? " ocorrência nesta área" : " ocorrências nesta área")));
              return div;
            }).addTo(camadaCalor);
          });
          limites.push([c.lat, c.lng]);
        });
        (dados.marcadores || []).forEach(function (m) {
          var marcador = L.circleMarker([m.lat, m.lng], {
            radius: 8, color: "#FFFFFF", weight: 2, fillColor: coresStatus[m.status] || "#1D6FE8", fillOpacity: 1
          });
          marcador.bindPopup(function () {
            var div = document.createElement("div");
            div.append(texto("strong", m.protocolo), document.createTextNode(" "), texto("span", m.status_rotulo, "font-weight:600"),
              document.createElement("br"), texto("span", m.tipo + " · " + m.data), document.createElement("br"));
            var link = texto("a", "Abrir detalhes da ocorrência"); link.href = m.url + "?origem=mapa";
            div.appendChild(link);
            return div;
          });
          marcador.addTo(camadaMarcadores);
          limites.push([m.lat, m.lng]);
        });
        if (limites.length) mapa.fitBounds(limites, { padding: [40, 40], maxZoom: 16 });
        var total = document.getElementById("total-mapa");
        if (total && typeof dados.total === "number") {
          total.textContent = dados.total + (dados.total === 1 ? " ocorrência com localização no período" : " ocorrências com localização no período");
        }
      })
      .catch(function () { caixa.classList.add("sem-mapa"); });

    // Alternância: só calor, só marcadores ou ambos (RF014).
    document.querySelectorAll("[data-camada]").forEach(function (botao) {
      botao.addEventListener("click", function () {
        var modo = botao.dataset.camada;
        document.querySelectorAll("[data-camada]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === botao)); });
        [[camadaCalor, modo !== "marcadores"], [camadaMarcadores, modo !== "calor"]].forEach(function (par) {
          if (par[1]) mapa.addLayer(par[0]); else mapa.removeLayer(par[0]);
        });
      });
    });
  } catch (erro) {
    caixa.classList.add("sem-mapa");
  }
})();
