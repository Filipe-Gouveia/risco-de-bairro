from django.db import transaction
from django.utils import timezone

from ocorrencias.exceptions import DenunciaInvalida, OcorrenciaNaoEncontrada
from ocorrencias.models import (
    SITUACOES_CONCLUSIVAS,
    DenunciaFalsa,
    Ocorrencia,
    RegistroHistorico,
    SituacaoDenuncia,
    TipoHistorico,
)

LIMITE_DO_MOTIVO = 1000
LIMITE_DA_JUSTIFICATIVA = 2000


class DenunciaService:
    """Registro e acompanhamento de possíveis denúncias falsas (RF013).

    Não existe método de exclusão: os registros documentam a decisão da Central.
    Este requisito também não aplica penalidades nem bloqueios (RF013 ⁶).
    """

    @staticmethod
    def listar():
        return list(
            DenunciaFalsa.objects.select_related("ocorrencia", "responsavel").order_by("-atualizada_em")
        )

    @staticmethod
    def obter_por_ocorrencia(codigo) -> DenunciaFalsa | None:
        return DenunciaFalsa.objects.select_related("ocorrencia", "responsavel").filter(ocorrencia__codigo=codigo).first()

    @staticmethod
    def salvar(codigo, *, responsavel, motivo: str, situacao: str, justificativa: str = "") -> DenunciaFalsa:
        motivo = (motivo or "").strip()
        justificativa = (justificativa or "").strip()
        if situacao not in SituacaoDenuncia.values:
            raise DenunciaInvalida("Selecione a situação da análise.", campo="situacao")
        if len(justificativa) > LIMITE_DA_JUSTIFICATIVA:
            raise DenunciaInvalida("A justificativa pode ter no máximo 2.000 caracteres.", campo="justificativa")
        if situacao in SITUACOES_CONCLUSIVAS and not justificativa:
            raise DenunciaInvalida(
                "A justificativa é obrigatória para concluir a análise.", campo="justificativa"
            )

        with transaction.atomic():
            ocorrencia = Ocorrencia.objects.select_for_update().filter(codigo=codigo).first()
            if ocorrencia is None:
                raise OcorrenciaNaoEncontrada()
            agora = timezone.now()
            denuncia = DenunciaFalsa.objects.select_for_update().filter(ocorrencia=ocorrencia).first()
            if denuncia is None:
                if not motivo:
                    raise DenunciaInvalida("Informe o motivo da suspeita para iniciar a análise.", campo="motivo")
                if len(motivo) > LIMITE_DO_MOTIVO:
                    raise DenunciaInvalida("O motivo pode ter no máximo 1.000 caracteres.", campo="motivo")
                denuncia = DenunciaFalsa(ocorrencia=ocorrencia, motivo=motivo, registrada_por=responsavel)
                anteriores = {"situacao": None, "justificativa": None}
                DenunciaService._historico(ocorrencia, "motivo", None, motivo, responsavel)
            else:
                if denuncia.concluida:
                    raise DenunciaInvalida("A análise já foi concluída e não pode ser alterada.")
                anteriores = {"situacao": denuncia.situacao, "justificativa": denuncia.justificativa}
            denuncia.situacao = situacao
            denuncia.justificativa = justificativa
            denuncia.responsavel = responsavel
            denuncia.atualizada_em = agora
            denuncia.concluida_em = agora if situacao in SITUACOES_CONCLUSIVAS else None
            denuncia.save()
            for campo in ("situacao", "justificativa"):
                if (anteriores[campo] or "") != getattr(denuncia, campo):
                    DenunciaService._historico(ocorrencia, campo, anteriores[campo], getattr(denuncia, campo),
                                               responsavel)
        return denuncia

    @staticmethod
    def _historico(ocorrencia, campo, anterior, novo, responsavel) -> None:
        RegistroHistorico.objects.create(
            ocorrencia=ocorrencia, tipo=TipoHistorico.DENUNCIA, campo=campo,
            valor_anterior=anterior or "", valor_novo=novo or "", responsavel=responsavel,
        )
