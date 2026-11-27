"""Estruturas de entrada dos services, preenchidas pelas views a partir dos forms."""

from dataclasses import dataclass, fields
from datetime import date


@dataclass
class Endereco:
    cep: str
    logradouro: str
    numero: str
    complemento: str
    bairro: str
    cidade: str
    uf: str

    @classmethod
    def de(cls, dados: dict) -> "Endereco":
        return cls(**{f.name: (dados.get(f.name) or "").strip() for f in fields(cls)})


@dataclass
class DadosMorador:
    nome: str
    cpf: str
    email: str
    telefone: str
    data_nascimento: date
    sexo: str
    senha: str
    endereco: Endereco


@dataclass
class DadosConta:
    """Campos que o próprio morador pode alterar (RF003)."""

    nome: str
    email: str
    telefone: str
    endereco: Endereco


@dataclass
class DadosIdentificacao:
    """Campos que a Central mantém na edição de usuários (RF011 ¹)."""

    nome: str
    cpf: str
    email: str
    telefone: str
    data_nascimento: date | None = None
    sexo: str = ""
