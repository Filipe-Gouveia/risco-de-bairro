from django import forms

from contas.forms.campos import (
    CamposDeEnderecoMixin,
    CamposDeIdentificacaoMixin,
    campo_cpf,
    campo_data_nascimento,
    campo_email,
    campo_nome,
    campo_sexo,
    campo_telefone,
)

DICA_SENHA = "Mínimo de 8 caracteres, com letras e números."


def campo_senha(rotulo: str, obrigatorio: bool = True, autocomplete: str = "new-password") -> forms.CharField:
    return forms.CharField(
        label=rotulo, required=obrigatorio, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": autocomplete}),
    )


class EntrarForm(forms.Form):
    """Acesso por CPF ou e-mail (RF002 ¹)."""

    identificador = forms.CharField(
        label="CPF ou e-mail", max_length=254,
        widget=forms.TextInput(attrs={"autocomplete": "username", "data-mascara": "cpf-ou-email", "autofocus": True}),
    )
    senha = campo_senha("Senha", autocomplete="current-password")


class CadastroForm(CamposDeIdentificacaoMixin, CamposDeEnderecoMixin, forms.Form):
    """Cadastro do morador (RF001). Todos os campos são obrigatórios, exceto o complemento."""

    nome = campo_nome()
    cpf = campo_cpf()
    telefone = campo_telefone()
    email = campo_email()
    data_nascimento = campo_data_nascimento()
    sexo = campo_sexo()
    foto = forms.FileField(label="Foto de perfil", widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png"}))
    senha = campo_senha("Senha")
    confirmar_senha = campo_senha("Confirmar senha")
    aceite = forms.BooleanField(
        label="Li e concordo com a Política de Privacidade",
        error_messages={"required": "É preciso concordar com a Política de Privacidade para criar a conta."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._criar_campos_de_endereco()
        self.order_fields(["nome", "cpf", "cep", "logradouro", "numero", "complemento", "bairro", "cidade", "uf",
                           "telefone", "email", "data_nascimento", "sexo", "foto", "senha", "confirmar_senha", "aceite"])

    def clean(self):
        dados = super().clean()
        if dados.get("senha") and dados.get("confirmar_senha") and dados["senha"] != dados["confirmar_senha"]:
            self.add_error("confirmar_senha", "As senhas não coincidem.")
        return dados


class MinhaContaForm(CamposDeIdentificacaoMixin, CamposDeEnderecoMixin, forms.Form):
    """Campos editáveis do RF003. CPF, nascimento e sexo são só exibidos pelo template."""

    nome = campo_nome()
    telefone = campo_telefone()
    email = campo_email()
    foto = forms.FileField(label="Trocar foto", required=False,
                           widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png"}))
    senha_atual = campo_senha("Senha atual", obrigatorio=False, autocomplete="current-password")
    nova_senha = campo_senha("Nova senha", obrigatorio=False)
    confirmar_nova_senha = campo_senha("Confirmar nova senha", obrigatorio=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._criar_campos_de_endereco()

    def clean(self):
        dados = super().clean()
        campos = ("senha_atual", "nova_senha", "confirmar_nova_senha")
        preenchidos = [c for c in campos if dados.get(c)]
        if preenchidos and len(preenchidos) < 3:
            for campo in campos:
                if not dados.get(campo):
                    self.add_error(campo, "Preencha os três campos para alterar a senha.")
        elif preenchidos and dados["nova_senha"] != dados["confirmar_nova_senha"]:
            self.add_error("confirmar_nova_senha", "As senhas não coincidem.")
        return dados


class TrocarSenhaForm(forms.Form):
    nova_senha = campo_senha("Nova senha")
    confirmar_nova_senha = campo_senha("Confirmar nova senha")

    def clean(self):
        dados = super().clean()
        if dados.get("nova_senha") and dados.get("nova_senha") != dados.get("confirmar_nova_senha"):
            self.add_error("confirmar_nova_senha", "As senhas não coincidem.")
        return dados
