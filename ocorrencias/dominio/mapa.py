"""Mapa de calor calculado no servidor (RF014 e RS009 ²).

As ocorrências são agrupadas em células de uma grade. O morador recebe só as
células (centro e quantidade), nunca as coordenadas de cada registro.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from core.dominio.coordenada import Coordenada


@dataclass(frozen=True)
class CelulaDeCalor:
    latitude: float
    longitude: float
    quantidade: int
    nivel: str

    def como_dict(self) -> dict:
        return {"lat": round(self.latitude, 5), "lng": round(self.longitude, 5), "quantidade": self.quantidade,
                "nivel": self.nivel}


class GradeDeCalor:
    """Agrupa pontos em células de aproximadamente `tamanho_metros` de lado."""

    def __init__(self, tamanho_metros: float = 250, minimo_por_celula: int = 1):
        self._tamanho_graus = tamanho_metros / 111_320
        self._minimo = minimo_por_celula

    def _celula(self, ponto: Coordenada) -> tuple[int, int]:
        return (math.floor(ponto.latitude / self._tamanho_graus), math.floor(ponto.longitude / self._tamanho_graus))

    def calcular(self, pontos: list[Coordenada]) -> list[CelulaDeCalor]:
        contagem = Counter(self._celula(p) for p in pontos)
        contagem = {c: q for c, q in contagem.items() if q >= self._minimo}
        if not contagem:
            return []
        return [
            CelulaDeCalor(
                latitude=(linha + 0.5) * self._tamanho_graus,
                longitude=(coluna + 0.5) * self._tamanho_graus,
                quantidade=quantidade,
                nivel=self._nivel(quantidade),
            )
            for (linha, coluna), quantidade in sorted(contagem.items())
        ]

    @staticmethod
    def _nivel(quantidade: int) -> str:
        """Faixas da legenda do RF014 ³: até 2 ocorrências é baixa, até 5 é média e acima disso é alta."""
        if quantidade >= 6:
            return "alta"
        if quantidade >= 3:
            return "media"
        return "baixa"
