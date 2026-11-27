from django.shortcuts import redirect
from django.urls import reverse


class TrocaDeSenhaObrigatoriaMiddleware:
    """Enquanto a senha temporária não for trocada, só a tela de troca fica disponível (RF011 ⁶)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = getattr(request, "user", None)
        if usuario is not None and usuario.is_authenticated and getattr(usuario, "deve_trocar_senha", False):
            liberadas = {reverse("contas:trocar_senha"), reverse("contas:sair")}
            if request.path not in liberadas and not request.path.startswith("/static/"):
                return redirect("contas:trocar_senha")
        return self.get_response(request)
