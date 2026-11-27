"""Filtros de apresentação usados nos templates (máscaras, iniciais e cores)."""

from django import template

register = template.Library()

CLASSES_STATUS = {
    "REGISTRADA": "chip-registrada",
    "EM_ANALISE": "chip-analise",
    "EM_ATENDIMENTO": "chip-atendimento",
    "ENCERRADA": "chip-encerrada",
}
CLASSES_RISCO = {"BAIXO": "chip-baixo", "MEDIO": "chip-medio", "ALTO": "chip-alto"}


@register.filter
def cpf(valor: str) -> str:
    """000.000.000-00"""
    d = "".join(c for c in str(valor or "") if c.isdigit())
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}" if len(d) == 11 else str(valor or "")


@register.filter
def cpf_mascarado(valor: str) -> str:
    """***.456.789-** (RS010 ²)"""
    d = "".join(c for c in str(valor or "") if c.isdigit())
    return f"***.{d[3:6]}.{d[6:9]}-**" if len(d) == 11 else "***"


@register.filter
def telefone(valor: str) -> str:
    """(00) 00000-0000"""
    d = "".join(c for c in str(valor or "") if c.isdigit())
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return str(valor or "")


@register.filter
def cep(valor: str) -> str:
    d = "".join(c for c in str(valor or "") if c.isdigit())
    return f"{d[:5]}-{d[5:]}" if len(d) == 8 else str(valor or "")


@register.filter
def iniciais(nome: str) -> str:
    partes = [p for p in str(nome or "").split() if len(p) > 2 or p == p.upper()]
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


@register.filter
def primeiro_nome(nome: str) -> str:
    return str(nome or "").split(" ")[0]


@register.filter
def tamanho_arquivo(bytes_: int) -> str:
    """2,4 MB ou 830 KB"""
    bytes_ = int(bytes_ or 0)
    if bytes_ >= 1024 * 1024:
        return f"{bytes_ / (1024 * 1024):.1f} MB".replace(".", ",")
    return f"{max(1, round(bytes_ / 1024))} KB"


@register.filter
def classe_status(codigo: str) -> str:
    return CLASSES_STATUS.get(codigo, "chip-registrada")


@register.filter
def classe_risco(codigo: str) -> str:
    return CLASSES_RISCO.get(codigo, "chip-neutro")


@register.filter
def obter(dicionario: dict, chave):
    return dicionario.get(chave) if dicionario else None


ROTULOS = {
    "REGISTRADA": "Registrada", "EM_ANALISE": "Em análise", "EM_ATENDIMENTO": "Em atendimento", "ENCERRADA": "Encerrada",
    "BAIXO": "Baixo", "MEDIO": "Médio", "ALTO": "Alto",
    "NAO_ANALISADA": "Não analisada", "CONFIRMADA": "Confirmada como falsa",
    "NAO_CARACTERIZADA": "Não caracterizada como falsa",
    "FURTO": "Furto", "ROUBO": "Roubo", "VIOLENCIA": "Violência", "ACIDENTE": "Acidente",
    "PESSOA_DESAPARECIDA": "Pessoa desaparecida", "INCENDIO": "Incêndio", "SITUACAO_SUSPEITA": "Situação suspeita",
    "OUTROS": "Outros",
}
CAMPOS = {
    "risco": "Classificação de risco", "observacoes": "Observações da análise",
    "verificacao_adicional": "Verificação adicional", "status": "Status", "situacao": "Situação da análise",
    "justificativa": "Justificativa", "motivo": "Motivo da suspeita",
}


@register.filter
def rotulo(codigo: str) -> str:
    """Texto de exibição de um código gravado no banco (status, risco, tipo ou situação)."""
    return ROTULOS.get(codigo, codigo or "")


@register.filter
def rotulo_status(codigo: str) -> str:
    return ROTULOS.get(codigo, codigo or "")


@register.filter
def nome_campo(campo: str) -> str:
    return CAMPOS.get(campo, campo)
