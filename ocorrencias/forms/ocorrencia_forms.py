from django import forms

from ocorrencias.forms.campos import CampoDeVariosArquivos, area_de_texto
from ocorrencias.models import OrigemLocal, Risco, SituacaoDenuncia, StatusOcorrencia, TipoOcorrencia

FORMATOS_DE_DATA = ["%d/%m/%Y", "%Y-%m-%d"]


class OcorrenciaForm(forms.Form):
    """Registro de ocorrência (RF004)."""

    tipo = forms.ChoiceField(label="Tipo de ocorrência", choices=[("", "Selecione"), *TipoOcorrencia.choices],
                             error_messages={"required": "Selecione o tipo de ocorrência."})
    origem_local = forms.ChoiceField(choices=OrigemLocal.choices, initial=OrigemLocal.RESIDENCIA,
                                     widget=forms.HiddenInput)
    latitude = forms.FloatField(required=False, min_value=-90, max_value=90, widget=forms.HiddenInput)
    longitude = forms.FloatField(required=False, min_value=-180, max_value=180, widget=forms.HiddenInput)
    logradouro = forms.CharField(label="Logradouro", max_length=150, required=False)
    numero = forms.CharField(label="Número", max_length=10, required=False)
    bairro = forms.CharField(label="Bairro", max_length=80, required=False)
    ponto_referencia = forms.CharField(label="Ponto de referência", max_length=150, required=False)
    descricao = forms.CharField(label="Descrição", max_length=1000, widget=area_de_texto(1000, 5),
                                error_messages={"required": "Descreva a situação."})
    evidencias = CampoDeVariosArquivos(
        label="Evidências (opcional)", required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["evidencias"].widget.attrs.update(
            {"accept": "image/jpeg,image/png,application/pdf,video/mp4", "multiple": True}
        )

    def clean_descricao(self):
        descricao = self.cleaned_data["descricao"].strip()
        if not descricao:
            raise forms.ValidationError("A descrição não pode ficar em branco.")
        return descricao

    def clean_evidencias(self):
        arquivos = self.cleaned_data["evidencias"]
        if len(arquivos) > 5:
            raise forms.ValidationError("Envie no máximo 5 arquivos.")
        return arquivos


class FiltroOcorrenciasForm(forms.Form):
    """Pesquisa por protocolo e filtros combináveis (RF006, RF007, RF012 e RF014)."""

    protocolo = forms.CharField(label="Pesquisar por protocolo", required=False, max_length=20)
    tipo = forms.ChoiceField(label="Tipo", required=False, choices=[("", "Todos"), *TipoOcorrencia.choices])
    status = forms.ChoiceField(label="Status", required=False, choices=[("", "Todos"), *StatusOcorrencia.choices])
    risco = forms.ChoiceField(
        label="Classificação de risco", required=False,
        choices=[("", "Todas"), *Risco.choices, ("NAO_CLASSIFICADA", "Não classificada")],
    )
    data_inicial = forms.DateField(label="De", required=False, input_formats=FORMATOS_DE_DATA,
                                   widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    data_final = forms.DateField(label="Até", required=False, input_formats=FORMATOS_DE_DATA,
                                 widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    localizacao = forms.CharField(label="Localização", required=False, max_length=100,
                                  widget=forms.TextInput(attrs={"placeholder": "Rua ou bairro"}))

    def __init__(self, *args, campos: list[str] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        if campos is not None:
            for nome in list(self.fields):
                if nome not in campos:
                    del self.fields[nome]

    def clean(self):
        dados = super().clean()
        inicio, fim = dados.get("data_inicial"), dados.get("data_final")
        if inicio and fim and inicio > fim:
            self.add_error("data_final", "A data final deve ser igual ou posterior à inicial.")
        return dados

    def filtros(self) -> dict:
        return self.cleaned_data if self.is_valid() else {}


class AnaliseForm(forms.Form):
    """Análise e classificação (RF008)."""

    risco = forms.ChoiceField(label="Classificação de risco", choices=Risco.choices, widget=forms.RadioSelect,
                              error_messages={"required": "Selecione a classificação de risco."})
    observacoes = forms.CharField(label="Observações da análise", required=False, max_length=2000,
                                  widget=area_de_texto(2000, 7))
    verificacao_adicional = forms.TypedChoiceField(
        label="Necessidade de verificação adicional", choices=[("nao", "Não"), ("sim", "Sim")],
        coerce=lambda valor: valor == "sim", initial="nao",
    )


class StatusForm(forms.Form):
    """Atualização de status (RF010)."""

    novo_status = forms.ChoiceField(label="Novo status", choices=StatusOcorrencia.choices, widget=forms.RadioSelect,
                                    error_messages={"required": "Selecione o novo status."})
    observacao = forms.CharField(label="Observação (opcional)", required=False, max_length=500,
                                 widget=area_de_texto(500, 4))
    justificativa = forms.CharField(label="Justificativa do retorno", required=False, max_length=1000,
                                    widget=area_de_texto(1000, 3))


class DenunciaForm(forms.Form):
    """Análise de possível denúncia falsa (RF013)."""

    motivo = forms.CharField(label="Motivo da suspeita", max_length=1000, widget=area_de_texto(1000, 4),
                             error_messages={"required": "Informe o motivo da suspeita."})
    situacao = forms.ChoiceField(label="Situação da análise", choices=SituacaoDenuncia.choices)
    justificativa = forms.CharField(label="Justificativa da conclusão", required=False, max_length=2000,
                                    widget=area_de_texto(2000, 5))

    def __init__(self, *args, motivo_bloqueado: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        if motivo_bloqueado:
            # O motivo é definido ao iniciar a análise e não muda depois.
            self.fields["motivo"].required = False
            self.fields["motivo"].disabled = True
