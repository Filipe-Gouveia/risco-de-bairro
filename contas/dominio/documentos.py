"""Objetos de valor para CPF e telefone.

Os dígitos ficam em um atributo privado e só são expostos pelas propriedades,
já validados e nos formatos usados pelo sistema (encapsulamento).
"""


class Cpf:
    """CPF com validação dos dígitos verificadores (RF001 ¹)."""

    def __init__(self, valor: str):
        digitos = "".join(c for c in str(valor) if c.isdigit())
        if not self._eh_valido(digitos):
            raise ValueError("CPF inválido.")
        self.__digitos = digitos

    @staticmethod
    def _calcular_digito(base: str) -> str:
        peso_inicial = len(base) + 1
        soma = sum(int(d) * (peso_inicial - i) for i, d in enumerate(base))
        resto = (soma * 10) % 11
        return str(0 if resto == 10 else resto)

    @classmethod
    def _eh_valido(cls, digitos: str) -> bool:
        if len(digitos) != 11 or digitos == digitos[0] * 11:
            return False
        primeiro = cls._calcular_digito(digitos[:9])
        segundo = cls._calcular_digito(digitos[:9] + primeiro)
        return digitos[9:] == primeiro + segundo

    @classmethod
    def eh_valido(cls, valor: str) -> bool:
        return cls._eh_valido("".join(c for c in str(valor) if c.isdigit()))

    @property
    def digitos(self) -> str:
        """Somente números, como é gravado no banco."""
        return self.__digitos

    @property
    def formatado(self) -> str:
        d = self.__digitos
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"

    @property
    def mascarado(self) -> str:
        """Exibição parcial usada na lista de usuários (RS010 ²)."""
        d = self.__digitos
        return f"***.{d[3:6]}.{d[6:9]}-**"

    def __eq__(self, outro):
        return isinstance(outro, Cpf) and outro.digitos == self.digitos

    def __hash__(self):
        return hash(self.__digitos)

    def __str__(self):
        return self.formatado

    def __repr__(self):
        return f"Cpf('{self.mascarado}')"


class Telefone:
    """Telefone com DDD no formato (00) 00000-0000 (RF001 ⁴)."""

    def __init__(self, valor: str):
        digitos = "".join(c for c in str(valor) if c.isdigit())
        if len(digitos) != 11 or digitos[0] == "0":
            raise ValueError("Informe o telefone no formato (00) 00000-0000.")
        self.__digitos = digitos

    @property
    def digitos(self) -> str:
        return self.__digitos

    @property
    def formatado(self) -> str:
        d = self.__digitos
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"

    def __str__(self):
        return self.formatado
