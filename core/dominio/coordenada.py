"""Objeto de valor que representa um ponto no mapa."""

import math
from dataclasses import dataclass
from decimal import Decimal

RAIO_DA_TERRA_METROS = 6_371_000


@dataclass(frozen=True)
class Coordenada:
    """Latitude e longitude em graus decimais.

    É imutável (`frozen=True`) e valida os limites ao ser criada, de modo que
    nenhuma parte do sistema trabalha com uma coordenada inválida.
    """

    latitude: float
    longitude: float

    def __post_init__(self):
        object.__setattr__(self, "latitude", float(self.latitude))
        object.__setattr__(self, "longitude", float(self.longitude))
        if not -90 <= self.latitude <= 90:
            raise ValueError("Latitude fora do intervalo de -90 a 90.")
        if not -180 <= self.longitude <= 180:
            raise ValueError("Longitude fora do intervalo de -180 a 180.")

    @classmethod
    def ou_nada(cls, latitude, longitude) -> "Coordenada | None":
        """Cria a coordenada quando os dois valores existem; caso contrário, devolve None."""
        if latitude is None or longitude is None:
            return None
        return cls(latitude, longitude)

    def distancia_metros(self, outra: "Coordenada") -> float:
        """Distância em metros pela fórmula de Haversine."""
        lat1, lat2 = math.radians(self.latitude), math.radians(outra.latitude)
        dlat = lat2 - lat1
        dlng = math.radians(outra.longitude - self.longitude)
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
        return 2 * RAIO_DA_TERRA_METROS * math.asin(math.sqrt(a))

    def caixa_ao_redor(self, raio_metros: float) -> tuple[float, float, float, float]:
        """Retângulo (lat_min, lat_max, lng_min, lng_max) que contém o círculo do raio.

        Usado para filtrar no banco antes do cálculo exato da distância.
        """
        dlat = math.degrees(raio_metros / RAIO_DA_TERRA_METROS)
        dlng = math.degrees(raio_metros / (RAIO_DA_TERRA_METROS * math.cos(math.radians(self.latitude))))
        return (self.latitude - dlat, self.latitude + dlat, self.longitude - dlng, self.longitude + dlng)

    def como_decimais(self) -> tuple[Decimal, Decimal]:
        """Valores com 6 casas, no formato gravado no banco."""
        return (Decimal(f"{self.latitude:.6f}"), Decimal(f"{self.longitude:.6f}"))
