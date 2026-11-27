"""Regras do texto dos alertas (RF009 ² e RS008)."""

import re

LIMITE = 280


class MensagemDeAlerta:
    """Mensagem de alerta que não pode identificar quem registrou a ocorrência.

    Recebe os dados que não podem aparecer (nome, telefone, CPF e número da casa)
    e recusa a mensagem que contiver algum deles. É uma verificação de apoio: a
    orientação da tela continua sendo a principal proteção.
    """

    def __init__(self, texto: str):
        self._texto = " ".join((texto or "").split())

    @property
    def texto(self) -> str:
        return self._texto

    def problemas(self, *, nome_do_autor: str = "", documentos: tuple[str, ...] = (), logradouro: str = "",
                  numero: str = "") -> list[str]:
        erros = []
        if not self._texto:
            erros.append("Escreva a mensagem do alerta.")
        if len(self._texto) > LIMITE:
            erros.append("A mensagem pode ter no máximo 280 caracteres.")
        minusculo = self._texto.lower()
        if nome_do_autor and self._contem_nome(minusculo, nome_do_autor.lower()):
            erros.append("Retire o nome de quem registrou a ocorrência.")
        digitos = re.sub(r"\D", "", self._texto)
        if any(doc and doc in digitos for doc in documentos):
            erros.append("Retire telefone ou CPF da mensagem.")
        if logradouro and numero and re.search(
            rf"{re.escape(logradouro.lower())}\s*,?\s*(n[ºo°.]*\s*)?{re.escape(numero.lower())}\b", minusculo
        ):
            erros.append("Informe apenas o nome da rua, sem o número.")
        return erros

    @staticmethod
    def _contem_nome(texto: str, nome: str) -> bool:
        partes = [p for p in nome.split() if len(p) > 2]
        # Considera identificação quando o nome e o sobrenome aparecem juntos.
        return len(partes) >= 2 and f"{partes[0]} {partes[-1]}" in texto or nome in texto
