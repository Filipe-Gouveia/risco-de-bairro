// Registro de ocorrência (RF004): mapa com marcador, localização do dispositivo e lista de evidências.
(function () {
  "use strict";
  var dados = JSON.parse(document.getElementById("dados-mapa").textContent);
  var form = document.getElementById("form-ocorrencia");
  var origem = form.querySelector("[name=origem_local]");
  var lat = form.querySelector("[name=latitude]");
  var lng = form.querySelector("[name=longitude]");
  var blocoResidencia = document.getElementById("local-residencia");
  var blocoOutro = document.getElementById("local-outro");
  var dicaOutro = document.getElementById("dica-outro-local");
  var dicaMapa = document.getElementById("dica-mapa");
  var caixaMapa = document.getElementById("mapa-registro");
  var mapa = null;
  var marcador = null;
  var carregou = false;

  function definirOrigem(valor, dica) {
    origem.value = valor;
    var residencia = valor === "RESIDENCIA";
    blocoResidencia.hidden = !residencia;
    blocoOutro.hidden = residencia;
    if (dica) dicaOutro.textContent = dica;
    var ponto = form.querySelector("[name=ponto_referencia]");
    var rotuloPonto = form.querySelector("label[for=" + ponto.id + "]");
    if (rotuloPonto) rotuloPonto.textContent = valor === "OUTRO" ? "Ponto de referência *" : "Ponto de referência";
  }

  function posicionar(latitude, longitude, centralizar) {
    lat.value = latitude.toFixed(6);
    lng.value = longitude.toFixed(6);
    if (!mapa) return;
    if (!marcador) {
      marcador = L.marker([latitude, longitude], { draggable: true, keyboard: true, title: "Local da ocorrência" }).addTo(mapa);
      marcador.on("dragend", function () {
        var p = marcador.getLatLng();
        posicionar(p.lat, p.lng, false);
        if (origem.value === "RESIDENCIA") {
          definirOrigem("MAPA", "Você ajustou o marcador. Informe a rua e o bairro do local marcado.");
        }
      });
    } else {
      marcador.setLatLng([latitude, longitude]);
    }
    if (centralizar) mapa.setView([latitude, longitude], 17);
  }

  // O mapa pode estar indisponível: nesse caso a ocorrência é registrada só com o texto (RF004 ¹⁰).
  try {
    if (typeof L === "undefined") throw new Error("Leaflet indisponível");
    var inicio = dados.residencia || dados.centro;
    mapa = L.map(caixaMapa, { zoomControl: true }).setView(inicio, dados.residencia ? 17 : dados.zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, attribution: "© OpenStreetMap"
    }).on("tileload", function () { carregou = true; caixaMapa.classList.remove("sem-mapa"); })
      .on("tileerror", function () { if (!carregou) caixaMapa.classList.add("sem-mapa"); })
      .addTo(mapa);
    if (dados.residencia && origem.value === "RESIDENCIA" && !lat.value) {
      // O marcador começa no endereço cadastrado; as coordenadas ficam vazias até ser movido.
      marcador = null;
      posicionar(dados.residencia[0], dados.residencia[1], false);
      lat.value = ""; lng.value = "";
    } else if (lat.value && lng.value) {
      posicionar(Number(lat.value), Number(lng.value), true);
    }
    mapa.on("click", function (e) {
      posicionar(e.latlng.lat, e.latlng.lng, false);
      if (origem.value === "RESIDENCIA") {
        definirOrigem("MAPA", "Você marcou outro ponto no mapa. Informe a rua e o bairro desse local.");
      }
    });
    if (!dados.residencia) dicaMapa.textContent = "Toque no mapa para marcar o local da ocorrência.";
  } catch (erro) {
    caixaMapa.classList.add("sem-mapa");
    dicaMapa.textContent = "Mapa indisponível: o local será registrado apenas pelo endereço em texto.";
  }

  document.getElementById("usar-localizacao").addEventListener("click", function () {
    // A localização só é obtida com a permissão do morador, neste momento (RNF005).
    if (!navigator.geolocation) { dicaMapa.textContent = "Este aparelho não informa a localização."; return; }
    dicaMapa.textContent = "Obtendo a localização do aparelho…";
    navigator.geolocation.getCurrentPosition(function (pos) {
      posicionar(pos.coords.latitude, pos.coords.longitude, true);
      definirOrigem("DISPOSITIVO", "Localização do aparelho marcada no mapa. Informe a rua e o bairro.");
      dicaMapa.textContent = "Arraste o marcador se precisar ajustar o local.";
    }, function () {
      dicaMapa.textContent = "Não foi possível obter a localização. Informe outro local.";
    }, { enableHighAccuracy: true, timeout: 10000 });
  });

  document.getElementById("outro-local").addEventListener("click", function () {
    definirOrigem("OUTRO", "Informe o logradouro, o bairro e um ponto de referência. Se puder, toque no mapa para marcar o local.");
    lat.value = ""; lng.value = "";
    if (marcador && mapa) { mapa.removeLayer(marcador); marcador = null; }
    form.querySelector("[name=logradouro]").focus();
  });

  // Lista de evidências: até 5 arquivos, com opção de remover antes do envio.
  var entrada = form.querySelector("[name=evidencias]");
  var lista = document.getElementById("lista-arquivos");
  var total = document.getElementById("total-arquivos");
  var selecionados = new DataTransfer();
  var icones = { video: "🎬", pdf: "📄", imagem: "🖼️" };

  function tamanho(bytes) {
    return bytes >= 1048576 ? (bytes / 1048576).toFixed(1).replace(".", ",") + " MB" : Math.max(1, Math.round(bytes / 1024)) + " KB";
  }

  function desenhar() {
    lista.innerHTML = "";
    Array.prototype.forEach.call(selecionados.files, function (arquivo, i) {
      var tipo = arquivo.type.indexOf("video") === 0 ? "video" : (arquivo.type === "application/pdf" ? "pdf" : "imagem");
      var item = document.createElement("div");
      item.className = "arquivo";
      var ico = document.createElement("span"); ico.className = "ico"; ico.textContent = icones[tipo];
      var nome = document.createElement("span"); nome.className = "nome"; nome.textContent = arquivo.name;
      var info = document.createElement("span"); info.textContent = tamanho(arquivo.size); nome.appendChild(info);
      var remover = document.createElement("button");
      remover.type = "button"; remover.className = "btn-link"; remover.textContent = "✕";
      remover.setAttribute("aria-label", "Remover " + arquivo.name);
      remover.addEventListener("click", function () {
        var novo = new DataTransfer();
        Array.prototype.forEach.call(selecionados.files, function (f, j) { if (j !== i) novo.items.add(f); });
        selecionados = novo; entrada.files = selecionados.files; desenhar();
      });
      item.append(ico, nome, remover);
      lista.appendChild(item);
    });
    total.textContent = selecionados.files.length + " de 5 arquivos";
  }

  entrada.addEventListener("change", function () {
    Array.prototype.forEach.call(entrada.files, function (f) {
      if (selecionados.files.length < 5) selecionados.items.add(f);
    });
    if (entrada.files.length + selecionados.files.length > 5) total.textContent = "Limite de 5 arquivos.";
    entrada.files = selecionados.files;
    desenhar();
  });
})();
