from django.contrib.auth import authenticate

from auditoria.models import Evento, Resultado
from auditoria.services import AuditoriaService
from contas.exceptions import CredenciaisInvalidas, MuitasTentativas
from contas.models import TipoTentativa
from contas.services.tentativas_service import TentativasService


class AutenticacaoService:
    """Verifica as credenciais e o limite de tentativas (RF002 e RS001).

    A view chama `login()` com o usuário devolvido, pois a sessão depende de `request` (ADR 0002).
    """

    @staticmethod
    def autenticar(identificador: str, senha: str, origem: str = ""):
        tentativas = TentativasService(TipoTentativa.LOGIN)
        if tentativas.bloqueado(identificador=identificador, origem=origem):
            AuditoriaService.registrar(Evento.LOGIN_BLOQUEADO, Resultado.NEGADO, origem=origem)
            raise MuitasTentativas()

        usuario = authenticate(None, identificador=identificador, password=senha)
        tentativas.registrar(sucesso=usuario is not None, identificador=identificador, origem=origem)
        if usuario is None:
            AuditoriaService.registrar(Evento.LOGIN_FALHA, Resultado.FALHA, origem=origem)
            if tentativas.bloqueado(identificador=identificador, origem=origem):
                # A 5ª falha aciona o impedimento, que também é registrado (RS001 ⁴).
                AuditoriaService.registrar(Evento.LOGIN_BLOQUEADO, Resultado.NEGADO, origem=origem)
            raise CredenciaisInvalidas()

        AuditoriaService.registrar(Evento.LOGIN_SUCESSO, usuario=usuario, origem=origem)
        return usuario

    @staticmethod
    def registrar_saida(usuario, origem: str = "") -> None:
        AuditoriaService.registrar(Evento.SAIDA, usuario=usuario, origem=origem)
