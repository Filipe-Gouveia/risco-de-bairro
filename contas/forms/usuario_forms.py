from django import forms

from contas.forms.campos import (
    CamposDeIdentificacaoMixin,
    campo_cpf,
    campo_data_nascimento,
    campo_email,
    campo_nome,
    campo_sexo,
    campo_telefone,
)
from contas.models import Perfil


class FiltroUsuariosForm(forms.Form):
    busca = forms.CharField(label="Pesquisar por nome, CPF ou e-mail", required=False, max_length=150)
    perfil = forms.ChoiceField(label="Perfil de acesso", required=False, choices=[("", "Todos"), *Perfil.choices])
    situacao = forms.ChoiceField(
        label="Situação", required=False, choices=[("", "Todas"), ("ATIVA", "Ativa"), ("INATIVA", "Inativa")]
    )


class NovoUsuarioCentralForm(CamposDeIdentificacaoMixin, forms.Form):
    """Só os dados necessários às contas da Central (RF011 ⁵ e RNF005)."""

    nome = campo_nome()
    cpf = campo_cpf()
    telefone = campo_telefone()
    email = campo_email()


class EditarUsuarioForm(CamposDeIdentificacaoMixin, forms.Form):
    """Edição pela Central (RF011 ¹). Nascimento e sexo aparecem só para contas de Morador."""

    nome = campo_nome()
    cpf = campo_cpf()
    email = campo_email()
    telefone = campo_telefone()
    data_nascimento = campo_data_nascimento()
    sexo = campo_sexo()

    def __init__(self, *args, eh_morador: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        if not eh_morador:
            del self.fields["data_nascimento"]
            del self.fields["sexo"]
