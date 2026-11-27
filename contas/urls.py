from django.urls import path

from contas import views

app_name = "contas"

urlpatterns = [
    path("entrar/", views.EntrarView.as_view(), name="entrar"),
    path("central/entrar/", views.EntrarCentralView.as_view(), name="entrar_central"),
    path("sair/", views.SairView.as_view(), name="sair"),
    path("cadastro/", views.CadastroView.as_view(), name="cadastro"),
    path("privacidade/", views.PoliticaPrivacidadeView.as_view(), name="privacidade"),
    path("conta/", views.MinhaContaView.as_view(), name="minha_conta"),
    path("trocar-senha/", views.TrocarSenhaView.as_view(), name="trocar_senha"),
    path("usuarios/<uuid:codigo>/foto/", views.FotoUsuarioView.as_view(), name="foto"),
    path("central/usuarios/", views.UsuarioListView.as_view(), name="usuarios"),
    path("central/usuarios/novo/", views.UsuarioCentralCreateView.as_view(), name="usuario_novo"),
    path("central/usuarios/senha-temporaria/", views.SenhaTemporariaView.as_view(), name="senha_temporaria"),
    path("central/usuarios/<uuid:codigo>/", views.UsuarioDetailView.as_view(), name="usuario_detalhe"),
    path("central/usuarios/<uuid:codigo>/editar/", views.UsuarioUpdateView.as_view(), name="usuario_editar"),
    path("central/usuarios/<uuid:codigo>/situacao/", views.UsuarioSituacaoView.as_view(), name="usuario_situacao"),
]
