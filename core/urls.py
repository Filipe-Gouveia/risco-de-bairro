from django.urls import include, path

from core.views import RaizView

urlpatterns = [
    path("", RaizView.as_view(), name="raiz"),
    path("", include("contas.urls")),
    path("", include("ocorrencias.urls")),
    path("", include("notificacoes.urls")),
]
