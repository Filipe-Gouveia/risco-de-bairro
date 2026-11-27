"""Regras de senha (RNF002 e RS003)."""

import secrets
import string


class PoliticaDeSenha:
    """Mínimo de 8 caracteres, com letras e números."""

    TAMANHO_MINIMO = 8

    def problemas(self, senha: str) -> list[str]:
        erros = []
        if len(senha) < self.TAMANHO_MINIMO:
            erros.append(f"A senha deve ter no mínimo {self.TAMANHO_MINIMO} caracteres.")
        if not any(c.isalpha() for c in senha) or not any(c.isdigit() for c in senha):
            erros.append("A senha deve conter letras e números.")
        return erros

    def aceita(self, senha: str) -> bool:
        return not self.problemas(senha)


class GeradorDeSenhaTemporaria:
    """Gera a senha exibida uma única vez na criação de conta da Central (RF011 ⁶).

    Formato do protótipo: três blocos separados por hífen, como K7m-Q2x-9Lp.
    Usa `secrets`, adequado para valores secretos (OWASP A04).
    """

    _ALFABETO = "".join(c for c in string.ascii_letters + string.digits if c not in "0OolI1")

    def __init__(self, politica: PoliticaDeSenha | None = None):
        self._politica = politica or PoliticaDeSenha()

    def gerar(self) -> str:
        while True:
            blocos = ["".join(secrets.choice(self._ALFABETO) for _ in range(3)) for _ in range(3)]
            senha = "-".join(blocos)
            if self._politica.aceita(senha):
                return senha
