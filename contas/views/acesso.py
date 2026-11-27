from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from contas.dominio.perfis import perfil_de
from contas.forms import CadastroForm, EntrarForm
from contas.services import AutenticacaoService, CadastroService, DadosMorador, Endereco
from core.exceptions import ErroDeDominio
from core.mixins import mostrar_erro_no_form, origem_da_requisicao

BACKEND = "contas.backends.CpfOuEmailBackend"


class EntrarView(View):
    """Acesso do morador, com o layout de celular (RF002)."""

    template_name = "contas/entrar.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect(perfil_de(request.user).rota_inicial)
        return render(request, self.template_name, {"form": EntrarForm(), "next": self._next(request.GET)})

    def post(self, request):
        form = EntrarForm(request.POST)
        proximo = self._next(request.POST)
        if not form.is_valid():
            # Campos vazios recebem a mesma mensagem genérica (RF002 ⁴).
            form.errors.clear()
            form.add_error(None, "CPF/e-mail ou senha inválidos.")
            return render(request, self.template_name, {"form": form, "next": proximo})
        try:
            usuario = AutenticacaoService.autenticar(
                form.cleaned_data["identificador"], form.cleaned_data["senha"], origem_da_requisicao(request)
            )
        except ErroDeDominio as erro:
            form.add_error(None, erro.mensagem)
            return render(request, self.template_name, {"form": form, "next": proximo})
        login(request, usuario)
        if proximo and url_has_allowed_host_and_scheme(proximo, allowed_hosts={request.get_host()},
                                                       require_https=request.is_secure()):
            return redirect(proximo)
        return redirect(perfil_de(usuario).rota_inicial)

    @staticmethod
    def _next(dados) -> str:
        return dados.get("next", "")


class EntrarCentralView(EntrarView):
    """Mesmo comportamento, com o layout de computador usado pela Central."""

    template_name = "contas/entrar_central.html"


class SairView(View):
    def post(self, request):
        if request.user.is_authenticated:
            AutenticacaoService.registrar_saida(request.user, origem_da_requisicao(request))
        logout(request)
        return redirect("contas:entrar")


class CadastroView(View):
    template_name = "contas/cadastro.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("raiz")
        return render(request, self.template_name, {"form": CadastroForm()})

    def post(self, request):
        form = CadastroForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})
        dados = form.cleaned_data
        try:
            usuario = CadastroService.cadastrar_morador(
                DadosMorador(
                    nome=dados["nome"], cpf=dados["cpf"], email=dados["email"], telefone=dados["telefone"],
                    data_nascimento=dados["data_nascimento"], sexo=dados["sexo"], senha=dados["senha"],
                    endereco=Endereco.de(dados),
                ),
                foto=dados["foto"],
                origem=origem_da_requisicao(request),
            )
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return render(request, self.template_name, {"form": form})
        login(request, usuario, backend=BACKEND)
        messages.success(request, "Conta criada com sucesso.")
        return redirect(perfil_de(usuario).rota_inicial)


class PoliticaPrivacidadeView(View):
    """Política de privacidade acessível antes do cadastro (RNF006)."""

    def get(self, request):
        return render(request, "contas/privacidade.html")
