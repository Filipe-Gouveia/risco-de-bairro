from django import forms


class AlertaForm(forms.Form):
    """Emissão de alerta (RF009). As opções de ocorrência são passadas pela view."""

    ocorrencia = forms.ChoiceField(label="Ocorrência relacionada",
                                   error_messages={"required": "Selecione a ocorrência."})
    mensagem = forms.CharField(
        label="Mensagem", max_length=280,
        widget=forms.Textarea(attrs={"rows": 4, "maxlength": 280, "data-contador": 280}),
        error_messages={"required": "Escreva a mensagem do alerta."},
    )

    def __init__(self, *args, ocorrencias=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ocorrencia"].choices = [("", "Selecione"), *[
            (str(o.codigo), f"{o.protocolo} · {o.get_tipo_display()}") for o in ocorrencias
        ]]
