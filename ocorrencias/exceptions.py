from core.exceptions import ErroDeDominio, RecursoNaoEncontrado
from ocorrencias.dominio.status import TransicaoInvalida


class OcorrenciaNaoEncontrada(RecursoNaoEncontrado):
    mensagem_padrao = "Ocorrência não encontrada."


class EvidenciaNaoEncontrada(RecursoNaoEncontrado):
    mensagem_padrao = "Evidência não encontrada."


class DadosDaOcorrenciaInvalidos(ErroDeDominio):
    pass


class AnaliseNaoPermitida(ErroDeDominio):
    mensagem_padrao = "A análise não pode ser alterada depois que a ocorrência é encerrada."


class DenunciaInvalida(ErroDeDominio):
    pass


__all__ = [
    "AnaliseNaoPermitida",
    "DadosDaOcorrenciaInvalidos",
    "DenunciaInvalida",
    "EvidenciaNaoEncontrada",
    "OcorrenciaNaoEncontrada",
    "TransicaoInvalida",
]
