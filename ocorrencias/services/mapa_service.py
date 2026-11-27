from django.urls import reverse
from django.utils import timezone

from core.dominio.coordenada import Coordenada
from core.dominio.datas import subtrair_meses
from ocorrencias.dominio.mapa import GradeDeCalor
from ocorrencias.models import Ocorrencia
from ocorrencias.services.filtros import FiltrosOcorrencia


class MapaService:
    """Dados do mapa de ocorrências (RF014).

    O morador recebe só as células do mapa de calor; as coordenadas exatas e os
    marcadores vão apenas para a Central (RF014 ⁵ e RS009).
    """

    def __init__(self, grade: GradeDeCalor | None = None):
        self._grade = grade or GradeDeCalor()

    @staticmethod
    def _com_coordenadas():
        # Ocorrências sem coordenadas ficam só nas listas (RF014 ²).
        return Ocorrencia.objects.filter(latitude__isnull=False, longitude__isnull=False)

    def calor_para_morador(self) -> dict:
        desde = subtrair_meses(timezone.now(), 3)
        pontos = self._com_coordenadas().filter(registrada_em__gte=desde).values_list("latitude", "longitude")
        celulas = self._grade.calcular([Coordenada(lat, lng) for lat, lng in pontos])
        return {"calor": [c.como_dict() for c in celulas]}

    def dados_para_central(self, filtros: FiltrosOcorrencia | None = None) -> dict:
        consulta = (filtros or FiltrosOcorrencia()).aplicar(self._com_coordenadas().select_related("analise"))
        ocorrencias = list(consulta.order_by("-registrada_em")[:2000])
        pontos = [Coordenada(o.latitude, o.longitude) for o in ocorrencias]
        return {
            "total": len(ocorrencias),
            "calor": [c.como_dict() for c in self._grade.calcular(pontos)],
            "marcadores": [
                {
                    "lat": float(o.latitude),
                    "lng": float(o.longitude),
                    "protocolo": o.protocolo,
                    "tipo": o.get_tipo_display(),
                    "data": timezone.localtime(o.registrada_em).strftime("%d/%m/%Y %H:%M"),
                    "status": o.status,
                    "status_rotulo": o.get_status_display(),
                    "url": reverse("ocorrencias:central_detalhe", kwargs={"codigo": o.codigo}),
                }
                for o in ocorrencias
            ],
        }
