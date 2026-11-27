from .central import (
    AnaliseView,
    CentralOcorrenciaDetailView,
    CentralOcorrenciasView,
    DenunciaSalvarView,
    DenunciasView,
    HistoricoView,
    MapaCentralDadosView,
    MapaCentralView,
    StatusView,
)
from .evidencias import EvidenciaView
from .morador import (
    InicioView,
    MapaMoradorDadosView,
    MapaMoradorView,
    MinhasOcorrenciasView,
    OcorrenciaCreateView,
    OcorrenciaDetailView,
    OcorrenciaEnviadaView,
)

__all__ = [
    "AnaliseView",
    "CentralOcorrenciaDetailView",
    "CentralOcorrenciasView",
    "DenunciaSalvarView",
    "DenunciasView",
    "EvidenciaView",
    "HistoricoView",
    "InicioView",
    "MapaCentralDadosView",
    "MapaCentralView",
    "MapaMoradorDadosView",
    "MapaMoradorView",
    "MinhasOcorrenciasView",
    "OcorrenciaCreateView",
    "OcorrenciaDetailView",
    "OcorrenciaEnviadaView",
    "StatusView",
]
