"""Escolha dos destinatários do alerta, no padrão Strategy (RF009 ⁴).

`CriterioPorRaio` e `CriterioPorBairro` implementam o mesmo método `selecionar`.
O `AlertaService` pede o critério adequado à ocorrência e o usa sem saber qual é.
"""

from abc import ABC, abstractmethod

from django.db.models import QuerySet

from contas.models import Perfil, Usuario
from core.dominio.coordenada import Coordenada
from notificacoes.models import CriterioAlerta

RAIO_DO_ALERTA_METROS = 500


class CriterioDeDestinatarios(ABC):
    codigo: str = ""

    def moradores_ativos(self) -> QuerySet:
        return Usuario.objects.filter(perfil=Perfil.MORADOR, is_active=True)

    @abstractmethod
    def selecionar(self, ocorrencia) -> list[int]:
        """Ids dos moradores que devem receber o alerta."""


class CriterioPorRaio(CriterioDeDestinatarios):
    """Moradores com residência a até 500 m do local da ocorrência."""

    codigo = CriterioAlerta.RAIO

    def __init__(self, raio_metros: float = RAIO_DO_ALERTA_METROS):
        self.raio_metros = raio_metros

    def selecionar(self, ocorrencia) -> list[int]:
        centro = Coordenada(ocorrencia.latitude, ocorrencia.longitude)
        lat_min, lat_max, lng_min, lng_max = centro.caixa_ao_redor(self.raio_metros)
        # Primeiro filtra no banco por um retângulo; depois calcula a distância exata.
        candidatos = self.moradores_ativos().filter(
            residencia_latitude__range=(lat_min, lat_max), residencia_longitude__range=(lng_min, lng_max)
        ).values_list("id", "residencia_latitude", "residencia_longitude")
        return [
            pk for pk, lat, lng in candidatos if centro.distancia_metros(Coordenada(lat, lng)) <= self.raio_metros
        ]


class CriterioPorBairro(CriterioDeDestinatarios):
    """Sem coordenadas da ocorrência, o alerta vai para todo o bairro."""

    codigo = CriterioAlerta.BAIRRO

    def selecionar(self, ocorrencia) -> list[int]:
        return list(self.moradores_ativos().filter(bairro__iexact=ocorrencia.bairro.strip()).values_list("id", flat=True))


def criterio_para(ocorrencia) -> CriterioDeDestinatarios:
    return CriterioPorRaio() if ocorrencia.tem_coordenadas else CriterioPorBairro()
