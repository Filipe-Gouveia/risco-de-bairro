// Comportamentos comuns dos formulários. As mesmas regras são validadas no servidor (RNF016).
(function () {
  "use strict";

  var digitos = function (v) { return (v || "").replace(/\D/g, ""); };

  var mascaras = {
    cpf: function (v) {
      var d = digitos(v).slice(0, 11);
      return d.replace(/^(\d{3})(\d)/, "$1.$2").replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3").replace(/\.(\d{3})(\d)/, ".$1-$2");
    },
    telefone: function (v) {
      var d = digitos(v).slice(0, 11);
      if (d.length <= 2) return d.length ? "(" + d : "";
      if (d.length <= 7) return "(" + d.slice(0, 2) + ") " + d.slice(2);
      return "(" + d.slice(0, 2) + ") " + d.slice(2, 7) + "-" + d.slice(7);
    },
    cep: function (v) {
      var d = digitos(v).slice(0, 8);
      return d.length > 5 ? d.slice(0, 5) + "-" + d.slice(5) : d;
    },
    data: function (v) {
      var d = digitos(v).slice(0, 8);
      if (d.length > 4) return d.slice(0, 2) + "/" + d.slice(2, 4) + "/" + d.slice(4);
      if (d.length > 2) return d.slice(0, 2) + "/" + d.slice(2);
      return d;
    },
    // RF002 ¹: só números recebem a máscara de CPF; com “@” o valor é tratado como e-mail.
    "cpf-ou-email": function (v) {
      if (/[^\d.\-\s]/.test(v)) return v;
      return mascaras.cpf(v);
    }
  };

  document.querySelectorAll("[data-mascara]").forEach(function (campo) {
    var aplicar = mascaras[campo.dataset.mascara];
    if (!aplicar) return;
    if (campo.dataset.mascara === "cpf-ou-email") campo.removeAttribute("inputmode");
    campo.value = aplicar(campo.value);
    campo.addEventListener("input", function () { campo.value = aplicar(campo.value); });
  });

  // Mostrar ou ocultar a senha (RF002).
  document.querySelectorAll("[data-mostrar-senha]").forEach(function (botao) {
    var campo = document.getElementById(botao.dataset.mostrarSenha);
    if (!campo) return;
    botao.addEventListener("click", function () {
      var mostrar = campo.type === "password";
      campo.type = mostrar ? "text" : "password";
      botao.setAttribute("aria-label", mostrar ? "Ocultar senha" : "Mostrar senha");
    });
  });

  // Contador de caracteres dos textos com limite.
  document.querySelectorAll("[data-contador-de]").forEach(function (contador) {
    var campo = document.getElementById(contador.dataset.contadorDe);
    if (!campo) return;
    var limite = Number(campo.getAttribute("maxlength") || campo.dataset.contador || 0);
    var sufixo = contador.textContent.indexOf("caracteres") >= 0 ? " caracteres" : "";
    var atualizar = function () {
      contador.textContent = campo.value.length.toLocaleString("pt-BR") + " / " + limite.toLocaleString("pt-BR") + sufixo;
    };
    campo.addEventListener("input", atualizar);
    atualizar();
  });

  // Mostra o nome do arquivo escolhido no lugar do texto do botão.
  document.querySelectorAll("[data-nome-arquivo]").forEach(function (rotulo) {
    var campo = document.getElementById(rotulo.dataset.nomeArquivo);
    if (!campo) return;
    campo.addEventListener("change", function () {
      if (campo.files && campo.files[0]) rotulo.textContent = campo.files[0].name;
    });
  });

  // Filtros que se aplicam ao serem alterados.
  document.querySelectorAll("[data-enviar-ao-mudar]").forEach(function (campo) {
    campo.addEventListener("change", function () { campo.form.submit(); });
  });

  // RF010: a justificativa aparece quando o novo status volta para um anterior.
  var formStatus = document.getElementById("form-status");
  if (formStatus) {
    var atual = Number(formStatus.dataset.ordemAtual);
    var caixa = document.getElementById("campo-justificativa");
    var atualizarJustificativa = function () {
      var marcado = formStatus.querySelector("input[name=novo_status]:checked");
      caixa.hidden = !(marcado && Number(marcado.dataset.ordem) < atual);
    };
    formStatus.querySelectorAll("input[name=novo_status]").forEach(function (r) {
      r.addEventListener("change", atualizarJustificativa);
    });
    atualizarJustificativa();
  }
})();
