"""Ciclo de status da ocorrência (RF010), no padrão de projeto State.

Cada status é uma classe filha de `EstadoDaOcorrencia`. As regras que mudam de
um status para outro ficam na própria classe (por exemplo, só “Encerrada” exige a
análise concluída), e o `FluxoDeStatus` decide a transição sem usar if/elif por status.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from core.exceptions import ErroDeDominio


class TransicaoInvalida(ErroDeDominio):
    pass


class EstadoDaOcorrencia(ABC):
    """Cada subclasse define codigo, rotulo, ordem e classe_css e pode mudar as regras abaixo."""

    ordem: int = 0
    classe_css: str = ""

    @property
    @abstractmethod
    def codigo(self) -> str:
        """Valor gravado no banco."""

    @property
    @abstractmethod
    def rotulo(self) -> str:
        """Texto exibido na tela."""

    def exige_analise_para_entrar(self) -> bool:
        return False

    def permite_revisar_analise(self) -> bool:
        """A classificação pode ser revista enquanto a ocorrência não estiver encerrada (RF008)."""
        return True

    def eh_retorno_para(self, novo: EstadoDaOcorrencia) -> bool:
        return novo.ordem < self.ordem

    def __eq__(self, outro):
        return isinstance(outro, EstadoDaOcorrencia) and outro.codigo == self.codigo

    def __hash__(self):
        return hash(self.codigo)

    def __str__(self):
        return self.rotulo


class Registrada(EstadoDaOcorrencia):
    codigo, rotulo, ordem, classe_css = "REGISTRADA", "Registrada", 1, "chip-registrada"


class EmAnalise(EstadoDaOcorrencia):
    codigo, rotulo, ordem, classe_css = "EM_ANALISE", "Em análise", 2, "chip-analise"


class EmAtendimento(EstadoDaOcorrencia):
    codigo, rotulo, ordem, classe_css = "EM_ATENDIMENTO", "Em atendimento", 3, "chip-atendimento"


class Encerrada(EstadoDaOcorrencia):
    codigo, rotulo, ordem, classe_css = "ENCERRADA", "Encerrada", 4, "chip-encerrada"

    def exige_analise_para_entrar(self) -> bool:
        # Toda ocorrência passa pela análise antes de ser encerrada (RF010 ³).
        return True

    def permite_revisar_analise(self) -> bool:
        return False


ESTADOS: dict[str, EstadoDaOcorrencia] = {
    estado.codigo: estado for estado in (Registrada(), EmAnalise(), EmAtendimento(), Encerrada())
}


def estado(codigo: str) -> EstadoDaOcorrencia:
    try:
        return ESTADOS[codigo]
    except KeyError as exc:
        raise TransicaoInvalida("Status desconhecido.", campo="novo_status") from exc


def estados_em_ordem() -> list[EstadoDaOcorrencia]:
    return sorted(ESTADOS.values(), key=lambda e: e.ordem)


@dataclass(frozen=True)
class Transicao:
    anterior: EstadoDaOcorrencia
    novo: EstadoDaOcorrencia
    eh_retorno: bool


class FluxoDeStatus:
    """Valida uma mudança de status de acordo com as regras do RF010."""

    def validar(self, atual: str, novo: str, *, justificativa: str, analise_concluida: bool) -> Transicao:
        anterior, proximo = estado(atual), estado(novo)
        if proximo == anterior:
            raise TransicaoInvalida("O novo status deve ser diferente do status atual.", campo="novo_status")
        if proximo.exige_analise_para_entrar() and not analise_concluida:
            raise TransicaoInvalida(
                "A ocorrência precisa ser analisada e classificada (RF008) antes de ser encerrada.",
                campo="novo_status",
            )
        retorno = anterior.eh_retorno_para(proximo)
        if retorno and not justificativa.strip():
            raise TransicaoInvalida("Informe a justificativa para retornar a um status anterior.", campo="justificativa")
        return Transicao(anterior=anterior, novo=proximo, eh_retorno=retorno)
