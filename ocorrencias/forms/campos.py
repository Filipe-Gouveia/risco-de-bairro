from django import forms


class EntradaDeVariosArquivos(forms.ClearableFileInput):
    allow_multiple_selected = True


class CampoDeVariosArquivos(forms.FileField):
    """Aceita vários arquivos em um só campo. O conteúdo é verificado no service (RS007)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", EntradaDeVariosArquivos())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        limpar = super().clean
        if isinstance(data, (list, tuple)):
            return [limpar(item, initial) for item in data if item]
        return [limpar(data, initial)] if data else []


def area_de_texto(limite: int, linhas: int = 4, **atributos) -> forms.Textarea:
    return forms.Textarea(attrs={"rows": linhas, "maxlength": limite, "data-contador": limite, **atributos})
