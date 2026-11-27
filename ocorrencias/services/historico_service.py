from django.core.paginator import Page, Paginator

from ocorrencias.models import ResumoHistorico
from ocorrencias.services.filtros import FiltrosOcorrencia

POR_PAGINA = 20


class HistoricoService:
    """Histórico de ocorrências da Central (RF012), lido da visão `vw_historico_ocorrencias`."""

    @staticmethod
    def listar(filtros: FiltrosOcorrencia | None = None, pagina=1) -> Page:
        filtros = filtros or FiltrosOcorrencia()
        consulta = ResumoHistorico.objects.all().order_by("-registrada_em", "-id")
        consulta = filtros.aplicar(consulta, campo_risco="risco")
        return Paginator(consulta, POR_PAGINA).get_page(pagina)
