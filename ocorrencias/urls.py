from django.urls import path

from ocorrencias import views

app_name = "ocorrencias"

urlpatterns = [
    # Morador
    path("inicio/", views.InicioView.as_view(), name="inicio"),
    path("ocorrencias/", views.MinhasOcorrenciasView.as_view(), name="minhas"),
    path("ocorrencias/nova/", views.OcorrenciaCreateView.as_view(), name="registrar"),
    path("ocorrencias/<uuid:codigo>/", views.OcorrenciaDetailView.as_view(), name="detalhe"),
    path("ocorrencias/<uuid:codigo>/enviada/", views.OcorrenciaEnviadaView.as_view(), name="enviada"),
    path("ocorrencias/<uuid:codigo>/evidencias/<uuid:evidencia>/", views.EvidenciaView.as_view(), name="evidencia"),
    path("mapa/", views.MapaMoradorView.as_view(), name="mapa"),
    path("mapa/dados/", views.MapaMoradorDadosView.as_view(), name="mapa_dados"),
    # Central de Segurança
    path("central/ocorrencias/", views.CentralOcorrenciasView.as_view(), name="central_lista"),
    path("central/ocorrencias/<uuid:codigo>/", views.CentralOcorrenciaDetailView.as_view(), name="central_detalhe"),
    path("central/ocorrencias/<uuid:codigo>/analise/", views.AnaliseView.as_view(), name="analise"),
    path("central/ocorrencias/<uuid:codigo>/status/", views.StatusView.as_view(), name="status"),
    path("central/ocorrencias/<uuid:codigo>/denuncia/", views.DenunciaSalvarView.as_view(), name="denuncia_salvar"),
    path("central/historico/", views.HistoricoView.as_view(), name="historico"),
    path("central/denuncias/", views.DenunciasView.as_view(), name="denuncias"),
    path("central/mapa/", views.MapaCentralView.as_view(), name="central_mapa"),
    path("central/mapa/dados/", views.MapaCentralDadosView.as_view(), name="central_mapa_dados"),
]
