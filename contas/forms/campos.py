"""Validações de formato reaproveitadas pelos forms de conta (herança por mixin)."""

import re

from django import forms

from contas.dominio.documentos import Cpf, Telefone
from contas.models import Sexo

UFS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]
FORMATOS_DE_DATA = ["%d/%m/%Y", "%Y-%m-%d"]


def entrada(mascara: str = "", **atributos) -> forms.TextInput:
    if mascara:
        atributos["data-mascara"] = mascara
        atributos.setdefault("inputmode", "numeric")
    return forms.TextInput(attrs=atributos)


def campo_nome() -> forms.CharField:
    return forms.CharField(label="Nome completo", max_length=150, widget=entrada(autocomplete="name"))


def campo_cpf() -> forms.CharField:
    return forms.CharField(label="CPF", max_length=14, widget=entrada("cpf", placeholder="000.000.000-00"))


def campo_telefone() -> forms.CharField:
    return forms.CharField(
        label="Telefone", max_length=15,
        widget=forms.TextInput(attrs={"type": "tel", "data-mascara": "telefone", "inputmode": "numeric",
                                      "placeholder": "(00) 00000-0000", "autocomplete": "tel"}),
    )


def campo_email() -> forms.EmailField:
    return forms.EmailField(
        label="E-mail", max_length=254, widget=forms.EmailInput(attrs={"autocomplete": "email"}),
        error_messages={"invalid": "Informe um e-mail válido."},
    )


def campo_data_nascimento(obrigatorio: bool = True) -> forms.DateField:
    return forms.DateField(
        label="Data de nascimento", required=obrigatorio, input_formats=FORMATOS_DE_DATA,
        widget=entrada("data", placeholder="DD/MM/AAAA"),
        error_messages={"invalid": "Informe a data no formato DD/MM/AAAA."},
    )


def campo_sexo(obrigatorio: bool = True) -> forms.ChoiceField:
    return forms.ChoiceField(label="Sexo", required=obrigatorio, choices=[("", "Selecione"), *Sexo.choices])


class CamposDeIdentificacaoMixin:
    """Limpa CPF e telefone para conter só dígitos, já validados."""

    def clean_nome(self):
        nome = " ".join(self.cleaned_data["nome"].split())
        if not nome:
            raise forms.ValidationError("Informe o nome completo.")
        return nome

    def clean_cpf(self):
        valor = self.cleaned_data["cpf"]
        try:
            return Cpf(valor).digitos
        except ValueError as exc:
            raise forms.ValidationError("CPF inválido.") from exc

    def clean_telefone(self):
        try:
            return Telefone(self.cleaned_data["telefone"]).digitos
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class CamposDeEnderecoMixin:
    """Campos de endereço do RF001 ² e ³. O CEP é preenchido pelo ViaCEP no navegador."""

    def _criar_campos_de_endereco(self):
        self.fields["cep"] = forms.CharField(label="CEP", max_length=9, widget=entrada("cep", placeholder="00000-000",
                                                                                  autocomplete="postal-code"))
        self.fields["logradouro"] = forms.CharField(label="Logradouro", max_length=150)
        self.fields["numero"] = forms.CharField(label="Número", max_length=10)
        self.fields["complemento"] = forms.CharField(label="Complemento", max_length=60, required=False)
        self.fields["bairro"] = forms.CharField(label="Bairro", max_length=80)
        self.fields["cidade"] = forms.CharField(label="Cidade", max_length=80)
        self.fields["uf"] = forms.CharField(label="Estado", max_length=2, widget=entrada(placeholder="UF"))

    def clean_cep(self):
        cep = self.cleaned_data["cep"]
        if not re.fullmatch(r"\d{5}-?\d{3}", cep.strip()):
            raise forms.ValidationError("Informe o CEP no formato 00000-000.")
        return cep.replace("-", "").strip()

    def clean_uf(self):
        uf = self.cleaned_data["uf"].strip().upper()
        if uf not in UFS:
            raise forms.ValidationError("Informe a sigla do estado, como AL.")
        return uf
