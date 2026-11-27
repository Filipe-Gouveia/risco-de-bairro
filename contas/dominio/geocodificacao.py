"""Conversão do endereço da residência em coordenadas (RF009 ⁴ e RNF019).

`Geocodificador` é a abstração usada pelos services. A implementação concreta é
escolhida pela configuração GEOCODIFICADOR: Nominatim em uso real, uma versão
desativada quando não há internet e uma versão falsa nos testes.
"""

from __future__ import annotations

import logging
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

import requests
from django.conf import settings
from django.utils.module_loading import import_string

from core.dominio.coordenada import Coordenada

logger = logging.getLogger("geocodificacao")


@dataclass(frozen=True)
class EnderecoResidencial:
    logradouro: str
    numero: str
    bairro: str
    cidade: str
    uf: str
    cep: str

    def chave(self) -> str:
        return "|".join(p.strip().lower() for p in (self.logradouro, self.numero, self.cidade, self.uf, self.cep))


class Geocodificador(ABC):
    @abstractmethod
    def buscar(self, endereco: EnderecoResidencial) -> Coordenada | None:
        """Devolve as coordenadas do endereço ou None se não for possível obtê-las."""


class GeocodificadorDesativado(Geocodificador):
    def buscar(self, endereco: EnderecoResidencial) -> Coordenada | None:
        return None


class GeocodificadorFalso(Geocodificador):
    """Usado nos testes: devolve coordenadas registradas, sem acessar a internet."""

    respostas: dict[str, Coordenada | None] = {}

    @classmethod
    def registrar(cls, logradouro: str, coordenada: Coordenada | None) -> None:
        cls.respostas[logradouro.strip().lower()] = coordenada

    @classmethod
    def limpar(cls) -> None:
        cls.respostas = {}

    def buscar(self, endereco: EnderecoResidencial) -> Coordenada | None:
        chave = endereco.logradouro.strip().lower()
        if chave in self.respostas:
            return self.respostas[chave]
        return Coordenada(*settings.MAPA_CENTRO)


class NominatimGeocodificador(Geocodificador):
    """Consulta o Nominatim respeitando a política de uso (RNF019).

    - no máximo uma requisição por segundo: as consultas aguardam a vez em fila (trava);
    - identificação do sistema no cabeçalho User-Agent;
    - resultados guardados em memória, para não repetir a consulta do mesmo endereço.
      As coordenadas também ficam gravadas na conta do morador.
    """

    INTERVALO_MINIMO = 1.0
    _trava = threading.Lock()
    _ultima_requisicao = 0.0
    _cache: dict[str, Coordenada | None] = {}

    def __init__(self, url: str | None = None, user_agent: str | None = None, tempo_limite: float = 5.0):
        self._url = url or settings.NOMINATIM_URL
        self._user_agent = user_agent or settings.NOMINATIM_USER_AGENT
        self._tempo_limite = tempo_limite

    def buscar(self, endereco: EnderecoResidencial) -> Coordenada | None:
        chave = endereco.chave()
        if chave in self._cache:
            return self._cache[chave]
        parametros = {
            "street": f"{endereco.numero} {endereco.logradouro}".strip(),
            "city": endereco.cidade,
            "state": endereco.uf,
            "postalcode": endereco.cep,
            "country": "Brasil",
            "format": "jsonv2",
            "limit": 1,
        }
        with self._trava:
            espera = self.INTERVALO_MINIMO - (time.monotonic() - NominatimGeocodificador._ultima_requisicao)
            if espera > 0:
                time.sleep(espera)
            try:
                resposta = requests.get(
                    self._url, params=parametros, headers={"User-Agent": self._user_agent}, timeout=self._tempo_limite
                )
                resposta.raise_for_status()
                resultados = resposta.json()
            except (requests.RequestException, ValueError):
                logger.warning("Nominatim indisponível; as coordenadas serão buscadas depois.")
                return None
            finally:
                NominatimGeocodificador._ultima_requisicao = time.monotonic()
        coordenada = None
        if resultados:
            try:
                coordenada = Coordenada(resultados[0]["lat"], resultados[0]["lon"])
            except (KeyError, ValueError, TypeError):
                coordenada = None
        self._cache[chave] = coordenada
        return coordenada


def geocodificador_configurado() -> Geocodificador:
    return import_string(settings.GEOCODIFICADOR)()
