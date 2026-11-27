// Ao escolher a ocorrência, recarrega a página para mostrar o risco e a quantidade de destinatários.
(function () {
  "use strict";
  var select = document.getElementById("id_ocorrencia");
  if (!select) return;
  select.addEventListener("change", function () {
    window.location.search = select.value ? "?ocorrencia=" + encodeURIComponent(select.value) : "";
  });
})();
