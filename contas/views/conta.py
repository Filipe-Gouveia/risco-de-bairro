from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views import View

from contas.dominio.perfis import perfil_de
from contas.exceptions import UsuarioNaoEncontrado
from contas.forms import MinhaContaForm, TrocarSenhaForm
from contas.services import ContaService, DadosConta, Endereco
from core.exceptions import ErroDeDominio
from core.mixins import MoradorRequeridoMixin, mostrar_erro_no_form


def _dados_iniciais(usuario) -> dict:
    campos = ("nome", "telefone", "email", "cep", "logradouro", "numero", "complemento", "bairro", "cidade", "uf")
    return {campo: getattr(usuario, campo) for campo in campos}


class MinhaContaView(MoradorRequeridoMixin, View):
    """“Minha conta” (RF003). O morador só vê e altera a própria conta (RF003 ⁹)."""

    template_name = "contas/minha_conta.html"

    def get(self, request):
        form = MinhaContaForm(initial=_dados_iniciais(request.user))
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = MinhaContaForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})
        dados = form.cleaned_data
        try:
            senha_alterada = ContaService.atualizar_minha_conta(
                request.user,
                DadosConta(nome=dados["nome"], email=dados["email"], telefone=dados["telefone"],
                           endereco=Endereco.de(dados)),
                nova_foto=dados.get("foto"),
                senha_atual=dados.get("senha_atual", ""),
                nova_senha=dados.get("nova_senha", ""),
            )
        except ErroDeDominio as erro:
            request.user.refresh_from_db()
            mostrar_erro_no_form(form, erro)
            return render(request, self.template_name, {"form": form})
        if senha_alterada:
            # Mantém esta sessão e encerra as demais sessões da conta (RS004 ³).
            update_session_auth_hash(request, request.user)
        messages.success(request, "Dados atualizados com sucesso.")
        return redirect("contas:minha_conta")


class TrocarSenhaView(LoginRequiredMixin, View):
    """Troca obrigatória da senha temporária no primeiro acesso da Central (RF011 ⁶)."""

    template_name = "contas/trocar_senha.html"

    def get(self, request):
        if not request.user.deve_trocar_senha:
            return redirect(perfil_de(request.user).rota_inicial)
        return render(request, self.template_name, {"form": TrocarSenhaForm()})

    def post(self, request):
        if not request.user.deve_trocar_senha:
            return redirect(perfil_de(request.user).rota_inicial)
        form = TrocarSenhaForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})
        try:
            ContaService.trocar_senha_temporaria(request.user, form.cleaned_data["nova_senha"])
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return render(request, self.template_name, {"form": form})
        update_session_auth_hash(request, request.user)
        messages.success(request, "Senha alterada. Bem-vindo(a) à Central de Segurança.")
        return redirect(perfil_de(request.user).rota_inicial)


class FotoUsuarioView(LoginRequiredMixin, View):
    """Entrega a foto de perfil apenas ao titular e à Central (RS007 ²)."""

    def get(self, request, codigo):
        try:
            foto = ContaService.obter_foto(codigo, request.user)
        except UsuarioNaoEncontrado as exc:
            raise Http404 from exc
        resposta = FileResponse(foto.open("rb"))
        resposta["Cache-Control"] = "private, max-age=300"
        return resposta
