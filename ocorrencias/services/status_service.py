from django.db import transaction
from django.utils import timezone

from notificacoes.services import NotificacaoService
from ocorrencias.dominio.status import FluxoDeStatus, Transicao
from ocorrencias.exceptions import DadosDaOcorrenciaInvalidos, OcorrenciaNaoEncontrada
from ocorrencias.models import Analise, Ocorrencia, RegistroHistorico, TipoHistorico

LIMITE_DA_OBSERVACAO = 500
LIMITE_DA_JUSTIFICATIVA = 1000


class StatusService:
    """Atualização manual do status pela Central (RF010)."""

    def __init__(self, fluxo: FluxoDeStatus | None = None):
        self._fluxo = fluxo or FluxoDeStatus()

    def atualizar(self, codigo, *, responsavel, novo_status: str, observacao: str = "",
                  justificativa: str = "") -> Transicao:
        observacao = (observacao or "").strip()
        justificativa = (justificativa or "").strip()
        if len(observacao) > LIMITE_DA_OBSERVACAO:
            raise DadosDaOcorrenciaInvalidos("A observação pode ter no máximo 500 caracteres.", campo="observacao")
        if len(justificativa) > LIMITE_DA_JUSTIFICATIVA:
            raise DadosDaOcorrenciaInvalidos("A justificativa pode ter no máximo 1.000 caracteres.", campo="justificativa")

        with transaction.atomic():
            ocorrencia = Ocorrencia.objects.select_for_update().filter(codigo=codigo).first()
            if ocorrencia is None:
                raise OcorrenciaNaoEncontrada()
            if ocorrencia.detalhes_eliminados:
                raise DadosDaOcorrenciaInvalidos("Os detalhes desta ocorrência já foram eliminados (RNF007).")
            transicao = self._fluxo.validar(
                ocorrencia.status, novo_status, justificativa=justificativa,
                analise_concluida=Analise.objects.filter(ocorrencia=ocorrencia).exists(),
            )
            ocorrencia.status = transicao.novo.codigo
            ocorrencia.status_atualizado_em = timezone.now()
            ocorrencia.save(update_fields=["status", "status_atualizado_em"])
            RegistroHistorico.objects.create(
                ocorrencia=ocorrencia, tipo=TipoHistorico.STATUS, campo="status",
                valor_anterior=transicao.anterior.codigo, valor_novo=transicao.novo.codigo,
                observacao=observacao, justificativa=justificativa if transicao.eh_retorno else "",
                responsavel=responsavel,
            )
            # A notificação faz parte da mesma operação: ou as duas são gravadas, ou nenhuma (RNF011).
            NotificacaoService.notificar_status(ocorrencia, transicao.novo.codigo)
        return transicao
