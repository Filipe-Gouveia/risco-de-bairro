"""Mixins de controle de acesso por perfil (RNF001).

`PerfilRequeridoMixin` concentra a verificação; as subclasses só dizem qual
perfil exigem (herança). Toda requisição é verificada no servidor, e não apenas
escondendo opções na tela.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

from auditoria.models import Evento, Resultado
from auditoria.services import AuditoriaService


def origem_da_requisicao(request) -> str:
    return request.META.get("REMOTE_ADDR", "")[:45]


class PerfilRequeridoMixin(LoginRequiredMixin):
    perfil_exigido: str = ""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.perfil != self.perfil_exigido:
            AuditoriaService.registrar(
                Evento.ACESSO_NEGADO, Resultado.NEGADO, usuario=request.user,
                origem=origem_da_requisicao(request), detalhe=request.path[:200],
            )
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class MoradorRequeridoMixin(PerfilRequeridoMixin):
    perfil_exigido = "MORADOR"


class CentralRequeridoMixin(PerfilRequeridoMixin):
    perfil_exigido = "CENTRAL"


def mostrar_erro_no_form(form, erro) -> None:
    """Coloca a mensagem de uma exceção de domínio no campo indicado, ou no topo do formulário."""
    campo = erro.campo if erro.campo in form.fields else None
    form.add_error(campo, erro.mensagem)
