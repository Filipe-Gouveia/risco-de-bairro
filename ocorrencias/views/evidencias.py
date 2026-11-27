from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import FileResponse, Http404
from django.views import View

from core.exceptions import RecursoNaoEncontrado
from ocorrencias.services import ConsultaOcorrenciaService

TIPOS_DE_CONTEUDO = {"jpg": "image/jpeg", "png": "image/png", "pdf": "application/pdf", "mp4": "video/mp4"}


class EvidenciaView(LoginRequiredMixin, View):
    """Entrega a evidência só ao dono da ocorrência e à Central (RS005 ³ e RS007 ²)."""

    def get(self, request, codigo, evidencia):
        try:
            arquivo = ConsultaOcorrenciaService.obter_evidencia(codigo, evidencia, request.user)
        except RecursoNaoEncontrado as exc:
            raise Http404 from exc
        extensao = arquivo.arquivo.name.rsplit(".", 1)[-1].lower()
        resposta = FileResponse(
            arquivo.arquivo.open("rb"), content_type=TIPOS_DE_CONTEUDO.get(extensao, "application/octet-stream"),
            filename=arquivo.nome_original, as_attachment=extensao == "pdf",
        )
        resposta["Cache-Control"] = "private, no-store"
        return resposta
