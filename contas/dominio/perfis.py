"""Perfis de acesso (RNF001).

Cada perfil é uma subclasse de `PerfilDeAcesso` e responde às mesmas perguntas
(para onde ir após o acesso, qual layout usar, quais áreas pode abrir). As views
chamam `perfil_de(usuario)` e usam o objeto sem testar qual é o perfil.
"""

from abc import ABC, abstractmethod


class PerfilDeAcesso(ABC):
    codigo: str = ""
    nome: str = ""

    @property
    @abstractmethod
    def rota_inicial(self) -> str:
        """Nome da rota exibida logo após o acesso (RF002 ³)."""

    @property
    @abstractmethod
    def layout(self) -> str:
        """Template base: celular para o morador, computador para a Central (RNF013)."""

    def pode_acessar(self, area: str) -> bool:
        return area in self.areas_permitidas

    areas_permitidas: frozenset[str] = frozenset()


class PerfilMorador(PerfilDeAcesso):
    codigo = "MORADOR"
    nome = "Morador"
    areas_permitidas = frozenset({"conta", "registrar", "minhas_ocorrencias", "notificacoes", "mapa_calor"})

    @property
    def rota_inicial(self) -> str:
        return "ocorrencias:inicio"

    @property
    def layout(self) -> str:
        return "base/morador.html"


class PerfilCentral(PerfilDeAcesso):
    codigo = "CENTRAL"
    nome = "Central de Segurança"
    areas_permitidas = frozenset(
        {"ocorrencias", "analise", "alertas", "status", "usuarios", "historico", "denuncias", "mapa_completo"}
    )

    @property
    def rota_inicial(self) -> str:
        return "ocorrencias:central_lista"

    @property
    def layout(self) -> str:
        return "base/central.html"


_PERFIS = {perfil.codigo: perfil for perfil in (PerfilMorador(), PerfilCentral())}


def perfil_de(usuario) -> PerfilDeAcesso:
    return _PERFIS[usuario.perfil]
