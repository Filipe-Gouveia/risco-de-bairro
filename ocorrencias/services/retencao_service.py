from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from auditoria.models import RegistroAuditoria
from ocorrencias.dominio.retencao import PoliticaDeRetencao
from ocorrencias.models import Analise, DenunciaFalsa, Evidencia, Ocorrencia, RegistroHistorico, TipoHistorico


@dataclass
class ResultadoRetencao:
    ocorrencias_resumidas: int = 0
    ocorrencias_anonimizadas: int = 0
    notificacoes_eliminadas: int = 0
    auditoria_eliminada: int = 0


class RetencaoService:
    """Procedimento automático de eliminação e anonimização (RNF007).

    É executado pelo comando `python manage.py aplicar_retencao`, agendado no servidor,
    e não por ação dos usuários.
    """

    def __init__(self, politica: PoliticaDeRetencao | None = None):
        self._politica = politica or PoliticaDeRetencao()

    def aplicar(self, agora=None) -> ResultadoRetencao:
        from notificacoes.models import Alerta, Notificacao

        agora = agora or timezone.now()
        resultado = ResultadoRetencao()
        with transaction.atomic():
            resultado.ocorrencias_resumidas = self._resumir_ocorrencias(self._politica.limite_detalhes(agora), agora)
            resultado.ocorrencias_anonimizadas = self._anonimizar_resumos(self._politica.limite_resumo(agora))
            limite_notificacoes = self._politica.limite_notificacoes(agora)
            resultado.notificacoes_eliminadas, _ = Notificacao.objects.filter(enviada_em__lt=limite_notificacoes).delete()
            Alerta.objects.filter(emitido_em__lt=limite_notificacoes).delete()
            resultado.auditoria_eliminada, _ = RegistroAuditoria.objects.filter(
                criado_em__lt=self._politica.limite_auditoria(agora)
            ).delete()
        return resultado

    @staticmethod
    def _resumir_ocorrencias(limite, agora) -> int:
        """Após 3 meses, mantém só protocolo, data, morador, local e tipo (RF004 e RF012 ⁶)."""
        ocorrencias = Ocorrencia.objects.filter(registrada_em__lt=limite, dados_eliminados_em__isnull=True)
        ids = list(ocorrencias.values_list("id", flat=True))
        if not ids:
            return 0
        for evidencia in Evidencia.objects.filter(ocorrencia_id__in=ids):
            evidencia.arquivo.delete(save=False)
        Evidencia.objects.filter(ocorrencia_id__in=ids).delete()
        Analise.objects.filter(ocorrencia_id__in=ids).delete()
        # O histórico das análises de denúncia segue o prazo de 5 anos do RF013.
        RegistroHistorico.objects.filter(ocorrencia_id__in=ids).exclude(tipo=TipoHistorico.DENUNCIA).delete()
        return Ocorrencia.objects.filter(id__in=ids).update(descricao=None, dados_eliminados_em=agora)

    @staticmethod
    def _anonimizar_resumos(limite) -> int:
        """Após 5 anos, o registro resumido e as análises de denúncia são eliminados (RF012 ⁵ e RF013)."""
        ids = list(Ocorrencia.objects.filter(registrada_em__lt=limite).values_list("id", flat=True))
        if not ids:
            return 0
        RegistroHistorico.objects.filter(ocorrencia_id__in=ids).delete()
        DenunciaFalsa.objects.filter(ocorrencia_id__in=ids).delete()
        from notificacoes.models import Alerta

        Alerta.objects.filter(ocorrencia_id__in=ids).delete()
        total, _ = Ocorrencia.objects.filter(id__in=ids).delete()
        return len(ids)
