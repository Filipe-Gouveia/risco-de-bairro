// Preenche o endereço a partir do CEP pelo ViaCEP, enviando somente o CEP (RF001 ³ e RNF019).
// Se o serviço falhar, o morador preenche os campos manualmente.
(function () {
  "use strict";
  var cep = document.querySelector("[data-mascara=cep]");
  if (!cep) return;
  var situacao = document.querySelector("[data-cep-situacao]");
  var form = cep.form;
  var campo = function (nome) { return form.querySelector("[name=" + nome + "]"); };
  var informar = function (texto, ok) {
    if (!situacao) return;
    situacao.textContent = texto;
    situacao.style.color = ok ? "#166534" : "#475569";
  };

  cep.addEventListener("input", function () {
    var d = cep.value.replace(/\D/g, "");
    if (d.length !== 8) { informar("", false); return; }
    informar("Buscando endereço…", false);
    fetch("https://viacep.com.br/ws/" + d + "/json/")
      .then(function (r) { if (!r.ok) throw new Error("indisponível"); return r.json(); })
      .then(function (dados) {
        if (dados.erro) { informar("CEP não encontrado. Preencha o endereço.", false); return; }
        campo("logradouro").value = dados.logradouro || campo("logradouro").value;
        campo("bairro").value = dados.bairro || campo("bairro").value;
        campo("cidade").value = dados.localidade || campo("cidade").value;
        campo("uf").value = dados.uf || campo("uf").value;
        informar("✓ Endereço preenchido pelo CEP", true);
        campo("numero").focus();
      })
      .catch(function () { informar("Serviço de CEP indisponível. Preencha o endereço.", false); });
  });
})();
