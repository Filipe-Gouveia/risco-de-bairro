from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from core.exceptions import ErroDeDominio
from core.mixins import CentralRequeridoMixin, MoradorRequeridoMixin, mostrar_erro_no_form
from notificacoes.exceptions import NotificacaoNaoEncontrada
from notificacoes.forms import AlertaForm
from notificacoes.models import TipoNotificacao
from notificacoes.services import AlertaService, NotificacaoService
from ocorrencias.exceptions import OcorrenciaNaoEncontrada


class NotificacoesView(MoradorRequeridoMixin, View):
    """Central de notificações do morador (RF009 ⁵ e ⁶)."""

    def get(self, request):
        somente_nao_lidas = request.GET.get("filtro") == "nao_lidas"
        pagina = NotificacaoService.listar(request.user, somente_nao_lidas=somente_nao_lidas,
                                           pagina=request.GET.get("pagina", 1))
        contexto = {"pagina": pagina, "somente_nao_lidas": somente_nao_lidas}
        return render(request, "notificacoes/morador/lista.html", contexto)


class MarcarLidaView(MoradorRequeridoMixin, View):
    def post(self, request, codigo):
        try:
            notificacao = NotificacaoService.marcar_como_lida(codigo, request.user)
        except NotificacaoNaoEncontrada as exc:
            raise Http404 from exc
        # Só a notificação de status leva à ocorrência, que é do próprio morador.
        if notificacao.tipo == TipoNotificacao.STATUS and request.POST.get("abrir"):
            return redirect("ocorrencias:detalhe", codigo=notificacao.ocorrencia.codigo)
        destino = reverse("notificacoes:lista")
        if request.POST.get("voltar") == "nao_lidas":
            destino += "?filtro=nao_lidas"
        return redirect(destino)


class MarcarTodasView(MoradorRequeridoMixin, View):
    def post(self, request):
        NotificacaoService.marcar_todas_como_lidas(request.user)
        return redirect("notificacoes:lista")


class AlertasView(CentralRequeridoMixin, View):
    """Emissão de alertas e envios recentes (RF009)."""

    template_name = "notificacoes/central/alertas.html"

    def _render(self, request, form, codigo=""):
        previa, erro_previa = None, ""
        if codigo:
            try:
                previa = AlertaService.previa(codigo)
            except OcorrenciaNaoEncontrada:
                erro_previa = "Ocorrência não encontrada."
            except ErroDeDominio as erro:
                erro_previa = erro.mensagem
        contexto = {"form": form, "previa": previa, "erro_previa": erro_previa,
                    "envios": AlertaService.envios_recentes()}
        return render(request, self.template_name, contexto)

    def get(self, request):
        codigo = request.GET.get("ocorrencia", "")
        form = AlertaForm(initial={"ocorrencia": codigo}, ocorrencias=AlertaService.ocorrencias_que_podem_gerar_alerta())
        return self._render(request, form, codigo)

    def post(self, request):
        form = AlertaForm(request.POST, ocorrencias=AlertaService.ocorrencias_que_podem_gerar_alerta())
        codigo = request.POST.get("ocorrencia", "")
        if not form.is_valid():
            return self._render(request, form, codigo)
        try:
            alerta = AlertaService.emitir(form.cleaned_data["ocorrencia"], mensagem=form.cleaned_data["mensagem"],
                                          responsavel=request.user)
        except OcorrenciaNaoEncontrada as exc:
            raise Http404 from exc
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return self._render(request, form, codigo)
        messages.success(request, f"Alerta enviado para {alerta.total_destinatarios} morador(es).")
        return redirect("notificacoes:alertas")
