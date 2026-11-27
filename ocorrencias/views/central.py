from django.conf import settings
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from core.exceptions import ErroDeDominio
from core.mixins import CentralRequeridoMixin, mostrar_erro_no_form
from ocorrencias.dominio.status import estado, estados_em_ordem
from ocorrencias.exceptions import OcorrenciaNaoEncontrada
from ocorrencias.forms import AnaliseForm, DenunciaForm, FiltroOcorrenciasForm, StatusForm
from ocorrencias.services import (
    AnaliseService,
    ConsultaOcorrenciaService,
    DenunciaService,
    FiltrosOcorrencia,
    HistoricoService,
    MapaService,
    StatusService,
)

# “Voltar” leva à lista de onde a ocorrência foi aberta (RF005).
ORIGENS = {
    "historico": ("ocorrencias:historico", "Voltar para o histórico"),
    "mapa": ("ocorrencias:central_mapa", "Voltar para o mapa"),
    "denuncias": ("ocorrencias:denuncias", "Voltar para denúncias falsas"),
    "lista": ("ocorrencias:central_lista", "Voltar para ocorrências"),
}


def _obter(codigo):
    try:
        return ConsultaOcorrenciaService.obter_para_central(codigo)
    except OcorrenciaNaoEncontrada as exc:
        raise Http404 from exc


class CentralOcorrenciasView(CentralRequeridoMixin, View):
    """Lista de ocorrências da Central (RF007)."""

    def get(self, request):
        filtro = FiltroOcorrenciasForm(request.GET)
        pagina = ConsultaOcorrenciaService.listar_para_central(
            FiltrosOcorrencia.de(filtro.filtros()), request.GET.get("pagina", 1)
        )
        return render(request, "ocorrencias/central/lista.html", {"filtro": filtro, "pagina": pagina})


class CentralOcorrenciaDetailView(CentralRequeridoMixin, View):
    """Detalhes completos, com dados do morador e análise (RF005 ⁴)."""

    def get(self, request, codigo):
        ocorrencia = _obter(codigo)
        rota, rotulo = ORIGENS.get(request.GET.get("origem", ""), ORIGENS["lista"])
        contexto = {
            "ocorrencia": ocorrencia,
            "analise": getattr(ocorrencia, "analise", None),
            "historico_status": ConsultaOcorrenciaService.historico_de_status(ocorrencia),
            "historico": list(ocorrencia.historico.all()),
            "voltar": {"rota": rota, "rotulo": rotulo},
            "mapa": {"zoom": 16, "ponto": [float(ocorrencia.latitude), float(ocorrencia.longitude)]}
            if ocorrencia.tem_coordenadas else None,
        }
        return render(request, "ocorrencias/central/detalhe.html", contexto)


class AnaliseView(CentralRequeridoMixin, View):
    """Analisar e classificar (RF008)."""

    template_name = "ocorrencias/central/analise.html"

    def _render(self, request, ocorrencia, form):
        return render(request, self.template_name, {"ocorrencia": ocorrencia, "form": form,
                                                    "pode_editar": estado(ocorrencia.status).permite_revisar_analise()
                                                    and not ocorrencia.detalhes_eliminados})

    def get(self, request, codigo):
        ocorrencia = _obter(codigo)
        analise = getattr(ocorrencia, "analise", None)
        inicial = {"verificacao_adicional": "nao"}
        if analise:
            inicial = {"risco": analise.risco, "observacoes": analise.observacoes,
                       "verificacao_adicional": "sim" if analise.verificacao_adicional else "nao"}
        return self._render(request, ocorrencia, AnaliseForm(initial=inicial))

    def post(self, request, codigo):
        ocorrencia = _obter(codigo)
        form = AnaliseForm(request.POST)
        if not form.is_valid():
            return self._render(request, ocorrencia, form)
        try:
            AnaliseService.salvar(codigo, responsavel=request.user, **form.cleaned_data)
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return self._render(request, ocorrencia, form)
        messages.success(request, "Análise salva.")
        return redirect("ocorrencias:central_detalhe", codigo=codigo)


class StatusView(CentralRequeridoMixin, View):
    """Atualizar status (RF010)."""

    template_name = "ocorrencias/central/status.html"

    def _render(self, request, ocorrencia, form):
        atual = estado(ocorrencia.status)
        opcoes = [
            {"estado": e, "atual": e == atual, "retorno": atual.eh_retorno_para(e),
             "exige_analise": e.exige_analise_para_entrar()}
            for e in estados_em_ordem()
        ]
        return render(request, self.template_name, {"ocorrencia": ocorrencia, "form": form, "opcoes": opcoes,
                                                    "atual": atual,
                                                    "analise": getattr(ocorrencia, "analise", None)})

    def get(self, request, codigo):
        return self._render(request, _obter(codigo), StatusForm())

    def post(self, request, codigo):
        ocorrencia = _obter(codigo)
        form = StatusForm(request.POST)
        if not form.is_valid():
            return self._render(request, ocorrencia, form)
        try:
            transicao = StatusService().atualizar(codigo, responsavel=request.user, **form.cleaned_data)
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return self._render(request, ocorrencia, form)
        messages.success(request, f"Status atualizado para {transicao.novo.rotulo}. O morador foi notificado.")
        return redirect("ocorrencias:central_detalhe", codigo=codigo)


class HistoricoView(CentralRequeridoMixin, View):
    """Histórico de ocorrências (RF012)."""

    def get(self, request):
        filtro = FiltroOcorrenciasForm(request.GET)
        pagina = HistoricoService.listar(FiltrosOcorrencia.de(filtro.filtros()), request.GET.get("pagina", 1))
        return render(request, "ocorrencias/central/historico.html", {"filtro": filtro, "pagina": pagina})


class DenunciasView(CentralRequeridoMixin, View):
    """Lista de análises de possíveis denúncias falsas e o formulário da selecionada (RF013)."""

    template_name = "ocorrencias/central/denuncias.html"

    def get(self, request):
        selecionada = request.GET.get("ocorrencia", "")
        contexto = {"denuncias": DenunciaService.listar()}
        if selecionada:
            contexto.update(self._formulario(selecionada))
        return render(request, self.template_name, contexto)

    @staticmethod
    def _formulario(codigo, form=None) -> dict:
        ocorrencia = _obter(codigo)
        denuncia = DenunciaService.obter_por_ocorrencia(codigo)
        if form is None:
            inicial = {"situacao": "NAO_ANALISADA"}
            if denuncia:
                inicial = {"motivo": denuncia.motivo, "situacao": denuncia.situacao,
                           "justificativa": denuncia.justificativa}
            form = DenunciaForm(initial=inicial, motivo_bloqueado=denuncia is not None)
        return {"ocorrencia": ocorrencia, "denuncia": denuncia, "form": form}


class DenunciaSalvarView(CentralRequeridoMixin, View):
    def post(self, request, codigo):
        denuncia = DenunciaService.obter_por_ocorrencia(codigo)
        form = DenunciaForm(request.POST, motivo_bloqueado=denuncia is not None,
                            initial={"motivo": denuncia.motivo} if denuncia else None)
        if form.is_valid():
            try:
                DenunciaService.salvar(codigo, responsavel=request.user, motivo=form.cleaned_data.get("motivo", ""),
                                       situacao=form.cleaned_data["situacao"],
                                       justificativa=form.cleaned_data["justificativa"])
            except OcorrenciaNaoEncontrada as exc:
                raise Http404 from exc
            except ErroDeDominio as erro:
                mostrar_erro_no_form(form, erro)
            else:
                messages.success(request, "Análise de denúncia salva.")
                return redirect(f"{reverse('ocorrencias:denuncias')}?ocorrencia={codigo}")
        contexto = {"denuncias": DenunciaService.listar(), **DenunciasView._formulario(codigo, form)}
        return render(request, DenunciasView.template_name, contexto)


class MapaCentralView(CentralRequeridoMixin, View):
    """Mapa com calor e marcadores (RF014)."""

    def get(self, request):
        filtro = FiltroOcorrenciasForm(request.GET, campos=["tipo", "status", "risco", "data_inicial", "data_final"])
        mapa = {"centro": list(settings.MAPA_CENTRO), "zoom": settings.MAPA_ZOOM}
        return render(request, "ocorrencias/central/mapa.html", {"filtro": filtro, "mapa": mapa})


class MapaCentralDadosView(CentralRequeridoMixin, View):
    def get(self, request):
        filtro = FiltroOcorrenciasForm(request.GET, campos=["tipo", "status", "risco", "data_inicial", "data_final"])
        return JsonResponse(MapaService().dados_para_central(FiltrosOcorrencia.de(filtro.filtros())))
