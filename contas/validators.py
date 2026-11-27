from django.core.exceptions import ValidationError

from contas.dominio.senhas import PoliticaDeSenha


class LetrasENumerosValidator:
    """Validador de senha do Django que aplica a `PoliticaDeSenha` (RNF002)."""

    def validate(self, password, user=None):
        problemas = PoliticaDeSenha().problemas(password)
        if problemas:
            raise ValidationError(problemas)

    def get_help_text(self):
        return "Mínimo de 8 caracteres, com letras e números."
