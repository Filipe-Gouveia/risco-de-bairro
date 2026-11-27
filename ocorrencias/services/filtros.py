from dataclasses import dataclass
from datetime import date

from django.db.models import Q, QuerySet


@dataclass
class FiltrosOcorrencia:
    """Pesquisa e filtros combináveis das listas (RF006, RF007, RF012 e RF014)."""

    protocolo: str = ""
    tipo: str = ""
    status: str = ""
    risco: str = ""
    data_inicial: date | None = None
    data_final: date | None = None
    localizacao: str = ""

    @classmethod
    def de(cls, dados: dict | None) -> "FiltrosOcorrencia":
        dados = dados or {}
        return cls(**{campo: dados.get(campo) or valor for campo, valor in cls().__dict__.items()})

    @property
    def ativos(self) -> bool:
        return any(self.__dict__.values())

    def aplicar(self, consulta: QuerySet, *, campo_risco: str = "analise__risco",
                campo_data: str = "registrada_em") -> QuerySet:
        if self.protocolo:
            consulta = consulta.filter(protocolo__icontains=self.protocolo.strip())
        if self.tipo:
            consulta = consulta.filter(tipo=self.tipo)
        if self.status:
            consulta = consulta.filter(status=self.status)
        if self.risco == "NAO_CLASSIFICADA":
            consulta = consulta.filter(**{f"{campo_risco}__isnull": True})
        elif self.risco:
            consulta = consulta.filter(**{campo_risco: self.risco})
        if self.data_inicial:
            consulta = consulta.filter(**{f"{campo_data}__date__gte": self.data_inicial})
        if self.data_final:
            consulta = consulta.filter(**{f"{campo_data}__date__lte": self.data_final})
        if self.localizacao:
            termo = self.localizacao.strip()
            consulta = consulta.filter(Q(logradouro__icontains=termo) | Q(bairro__icontains=termo))
        return consulta
