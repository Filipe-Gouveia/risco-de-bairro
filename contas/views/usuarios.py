from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views import View

from contas.exceptions import UsuarioNaoEncontrado
from contas.forms import EditarUsuarioForm, FiltroUsuariosForm, NovoUsuarioCentralForm
from contas.services import DadosIdentificacao, UsuarioService
from core.exceptions import ErroDeDominio
from core.mixins import CentralRequeridoMixin, mostrar_erro_no_form

CHAVE_SENHA_TEMPORARIA = "senha_temporaria"


class UsuarioListView(CentralRequeridoMixin, View):
    """Lista de usuários com CPF mascarado (RF011 e RS010 ²)."""

    def get(self, request):
        filtro = FiltroUsuariosForm(request.GET)
        filtros = filtro.cleaned_data if filtro.is_valid() else {}
        pagina = UsuarioService.listar(
            busca=filtros.get("busca", ""), perfil=filtros.get("perfil", ""),
            situacao=filtros.get("situacao", ""), pagina=request.GET.get("pagina", 1),
        )
        return render(request, "contas/usuarios/lista.html", {"filtro": filtro, "pagina": pagina})


class UsuarioDetailView(CentralRequeridoMixin, View):
    def get(self, request, codigo):
        try:
            usuario = UsuarioService.obter(codigo)
        except UsuarioNaoEncontrado as exc:
            raise Http404 from exc
        historico = UsuarioService.historico(usuario)
        return render(request, "contas/usuarios/detalhe.html", {"usuario": usuario, "historico": historico})


class UsuarioUpdateView(CentralRequeridoMixin, View):
    template_name = "contas/usuarios/editar.html"

    def _obter(self, codigo):
        try:
            return UsuarioService.obter(codigo)
        except UsuarioNaoEncontrado as exc:
            raise Http404 from exc

    def get(self, request, codigo):
        usuario = self._obter(codigo)
        inicial = {"nome": usuario.nome, "cpf": usuario.cpf, "email": usuario.email, "telefone": usuario.telefone,
                   "data_nascimento": usuario.data_nascimento, "sexo": usuario.sexo}
        form = EditarUsuarioForm(initial=inicial, eh_morador=usuario.eh_morador)
        return render(request, self.template_name, {"form": form, "usuario": usuario})

    def post(self, request, codigo):
        usuario = self._obter(codigo)
        form = EditarUsuarioForm(request.POST, eh_morador=usuario.eh_morador)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form, "usuario": usuario})
        dados = form.cleaned_data
        try:
            UsuarioService.atualizar(
                codigo,
                DadosIdentificacao(nome=dados["nome"], cpf=dados["cpf"], email=dados["email"],
                                   telefone=dados["telefone"], data_nascimento=dados.get("data_nascimento"),
                                   sexo=dados.get("sexo", "")),
                responsavel=request.user,
            )
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return render(request, self.template_name, {"form": form, "usuario": usuario})
        messages.success(request, "Dados do usuário atualizados.")
        return redirect("contas:usuario_detalhe", codigo=codigo)


class UsuarioSituacaoView(CentralRequeridoMixin, View):
    """Ativar ou inativar uma conta (RF011 ³)."""

    def post(self, request, codigo):
        ativa = request.POST.get("situacao") == "ATIVA"
        try:
            usuario = UsuarioService.alterar_situacao(codigo, ativa=ativa, responsavel=request.user)
        except UsuarioNaoEncontrado as exc:
            raise Http404 from exc
        except ErroDeDominio as erro:
            messages.error(request, erro.mensagem)
        else:
            messages.success(request, f"Conta de {usuario.nome} {'ativada' if ativa else 'inativada'}.")
        return redirect("contas:usuarios")


class UsuarioCentralCreateView(CentralRequeridoMixin, View):
    template_name = "contas/usuarios/novo.html"

    def get(self, request):
        return render(request, self.template_name, {"form": NovoUsuarioCentralForm()})

    def post(self, request):
        form = NovoUsuarioCentralForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})
        try:
            usuario, senha = UsuarioService.criar_central(responsavel=request.user, **form.cleaned_data)
        except ErroDeDominio as erro:
            mostrar_erro_no_form(form, erro)
            return render(request, self.template_name, {"form": form})
        request.session[CHAVE_SENHA_TEMPORARIA] = {"nome": usuario.nome, "senha": senha}
        return redirect("contas:senha_temporaria")


class SenhaTemporariaView(CentralRequeridoMixin, View):
    """Exibe a senha temporária uma única vez: ela sai da sessão ao ser mostrada (RF011 ⁶)."""

    def get(self, request):
        dados = request.session.pop(CHAVE_SENHA_TEMPORARIA, None)
        if dados is None:
            return redirect("contas:usuarios")
        resposta = render(request, "contas/usuarios/senha_temporaria.html", {"dados": dados})
        resposta["Cache-Control"] = "no-store"
        return resposta
