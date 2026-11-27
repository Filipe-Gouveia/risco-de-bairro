from django.shortcuts import redirect
from django.views import View

from contas.dominio.perfis import perfil_de


class RaizView(View):
    """Leva o usuário à área do seu perfil ou à tela de acesso (RF002 ³)."""

    def get(self, request):
        if not request.user.is_authenticated:
            return redirect("contas:entrar")
        return redirect(perfil_de(request.user).rota_inicial)
