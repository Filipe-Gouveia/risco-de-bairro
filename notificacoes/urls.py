from django.urls import path

from notificacoes import views

app_name = "notificacoes"

urlpatterns = [
    path("notificacoes/", views.NotificacoesView.as_view(), name="lista"),
    path("notificacoes/marcar-todas/", views.MarcarTodasView.as_view(), name="marcar_todas"),
    path("notificacoes/<uuid:codigo>/lida/", views.MarcarLidaView.as_view(), name="marcar_lida"),
    path("central/alertas/", views.AlertasView.as_view(), name="alertas"),
]
