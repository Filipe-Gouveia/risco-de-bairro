from django.conf import settings
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views import View

from core.exceptions import ErroDeDominio
from core.mixins import MoradorRequeridoMixin, mostrar_erro_no_form
from notificacoes.services import NotificacaoService
from ocorrencias.exceptions import OcorrenciaNaoEncontrada
from ocorrencias.forms import FiltroOcorrenciasForm, OcorrenciaForm
from ocorrencias.services import (
    ConsultaOcorrenciaService,
    DadosOcorrencia,
    FiltrosOcorrencia,
    MapaService,
    RegistroOcorrenciaService,
)

CAMPOS_FILTRO_MORADOR = ["protocolo", "tipo", "status", "data_inicial", "data_final"]


class InicioView(MoradorRequeridoMixin, View):
    """Tela inicial do morador, exibida após o acesso (RF002 ³)."""

    def get(self, request):
        contexto = {
            "recentes": ConsultaOcorrenciaService.recentes_do_morador(request.user),
            "alertas": NotificacaoService.alertas_recentes(request.user),
        }
        return render(request, "ocorrencias/morador/inicio.html", contexto)


class OcorrenciaCreateView(MoradorRequeridoMixin, View):
    """Registro de ocorrência (RF004)."""

    template_name = "ocorrencias/morador/registrar.html"

    def _contexto(self, request, form):
        usuario = request.user
        # As coordenadas da residência só vão para o próprio titular, para posicionar o marcador
        # inicial (RF004 ²). Nunca são enviadas a outros usuários (RS009).
        mapa = {
            "centro": list(settings.MAPA_CENTRO),
            "zoom": settings.MAPA_ZOOM,
            "residencia": (
                [float(usuario.residencia_latitude), float(usuario.residencia_longitude)]
                if usuario.residencia_latitude is not None else None
            ),
        }
        return {"form": form, "mapa": mapa}

    def get(self, request):
        return render(request, self.template_name, self._contexto(request, OcorrenciaForm()))

    def post(self, request):
        form = OcorrenciaForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, self.template_name, self._contexto(request, form))
        dados = form.cleaned_data
        try:
            ocorrencia = RegistroOcorrenciaService.registrar(
                request.user,
                DadosOcorrencia(
                    tipo=dados["tipo"], descricao=dados["descricao"], origem_local=dados["origem_local"],
                    logradouro=dados["logradouro"], numero=dados["numero"], bairro=dados["bairro"],
                    ponto_referencia=dados["ponto_referencia"], latitude=dados["latitude"],
                    longitude=dados["longitude"],
                ),
                arquivos=dados["evidencias"],
            )
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return render(request, self.template_name, self._contexto(request, form))
        return redirect("ocorrencias:enviada", codigo=ocorrencia.codigo)


class OcorrenciaEnviadaView(MoradorRequeridoMixin, View):
    """Confirmação com o protocolo (RF004 ⁶)."""

    def get(self, request, codigo):
        try:
            ocorrencia = ConsultaOcorrenciaService.obter_do_morador(codigo, request.user)
        except OcorrenciaNaoEncontrada as exc:
            raise Http404 from exc
        return render(request, "ocorrencias/morador/enviada.html", {"ocorrencia": ocorrencia})


class MinhasOcorrenciasView(MoradorRequeridoMixin, View):
    """“Minhas ocorrências” com pesquisa e filtros (RF006)."""

    def get(self, request):
        filtro = FiltroOcorrenciasForm(request.GET, campos=CAMPOS_FILTRO_MORADOR)
        pagina = ConsultaOcorrenciaService.listar_do_morador(
            request.user, FiltrosOcorrencia.de(filtro.filtros()), request.GET.get("pagina", 1)
        )
        return render(request, "ocorrencias/morador/lista.html", {"filtro": filtro, "pagina": pagina})


class OcorrenciaDetailView(MoradorRequeridoMixin, View):
    """Detalhes para o morador, sem observações internas (RF005 ³ e ⁵)."""

    def get(self, request, codigo):
        try:
            ocorrencia = ConsultaOcorrenciaService.obter_do_morador(codigo, request.user)
        except OcorrenciaNaoEncontrada as exc:
            raise Http404 from exc
        contexto = {
            "ocorrencia": ocorrencia,
            "historico": ConsultaOcorrenciaService.historico_para_morador(ocorrencia),
            "mapa": {"zoom": 16, "ponto": [float(ocorrencia.latitude), float(ocorrencia.longitude)]}
            if ocorrencia.tem_coordenadas else None,
        }
        return render(request, "ocorrencias/morador/detalhe.html", contexto)


class MapaMoradorView(MoradorRequeridoMixin, View):
    """Mapa de calor do bairro, sem marcadores (RF014 ⁵)."""

    def get(self, request):
        mapa = {"centro": list(settings.MAPA_CENTRO), "zoom": settings.MAPA_ZOOM}
        return render(request, "ocorrencias/morador/mapa.html", {"mapa": mapa})


class MapaMoradorDadosView(MoradorRequeridoMixin, View):
    """Só as células do mapa de calor, calculadas no servidor (RS009 ²)."""

    def get(self, request):
        return JsonResponse(MapaService().calor_para_morador())
