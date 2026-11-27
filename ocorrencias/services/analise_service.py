from django.db import transaction
from django.utils import timezone

from ocorrencias.dominio.status import estado
from ocorrencias.exceptions import AnaliseNaoPermitida, DadosDaOcorrenciaInvalidos, OcorrenciaNaoEncontrada
from ocorrencias.models import Analise, Ocorrencia, RegistroHistorico, Risco, TipoHistorico

LIMITE_DAS_OBSERVACOES = 2000


class AnaliseService:
    """Análise e classificação de risco pela Central (RF008)."""

    @staticmethod
    def salvar(codigo, *, responsavel, risco: str, observacoes: str = "", verificacao_adicional: bool = False) -> Analise:
        if risco not in Risco.values:
            raise DadosDaOcorrenciaInvalidos("Selecione a classificação de risco.", campo="risco")
        observacoes = (observacoes or "").strip()
        if len(observacoes) > LIMITE_DAS_OBSERVACOES:
            raise DadosDaOcorrenciaInvalidos("As observações podem ter no máximo 2.000 caracteres.", campo="observacoes")

        with transaction.atomic():
            ocorrencia = Ocorrencia.objects.select_for_update().filter(codigo=codigo).first()
            if ocorrencia is None:
                raise OcorrenciaNaoEncontrada()
            if ocorrencia.detalhes_eliminados or not estado(ocorrencia.status).permite_revisar_analise():
                raise AnaliseNaoPermitida()
            analise = Analise.objects.filter(ocorrencia=ocorrencia).first()
            novos = {"risco": risco, "observacoes": observacoes, "verificacao_adicional": verificacao_adicional}
            anteriores = (
                {campo: getattr(analise, campo) for campo in novos} if analise else dict.fromkeys(novos, None)
            )
            if analise is None:
                analise = Analise(ocorrencia=ocorrencia)
            for campo, valor in novos.items():
                setattr(analise, campo, valor)
            analise.responsavel = responsavel
            analise.analisada_em = timezone.now()
            analise.save()
            # Cada valor alterado vai para o histórico com o anterior e o novo (RF008, ALTERAÇÃO).
            for campo, valor in novos.items():
                if anteriores[campo] != valor:
                    RegistroHistorico.objects.create(
                        ocorrencia=ocorrencia, tipo=TipoHistorico.ANALISE, campo=campo,
                        valor_anterior=_texto(anteriores[campo]), valor_novo=_texto(valor), responsavel=responsavel,
                    )
        return analise


def _texto(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    return str(valor)
