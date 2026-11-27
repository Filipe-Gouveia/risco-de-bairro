"""Cálculos de datas usados nas regras de idade e de retenção."""

import calendar
from datetime import date, datetime


def subtrair_meses(momento: datetime | date, meses: int):
    """Volta `meses` meses no calendário, ajustando o dia ao fim do mês quando preciso."""
    mes_total = momento.year * 12 + (momento.month - 1) - meses
    ano, mes = divmod(mes_total, 12)
    mes += 1
    dia = min(momento.day, calendar.monthrange(ano, mes)[1])
    return momento.replace(year=ano, month=mes, day=dia)


def idade_em(nascimento: date, referencia: date) -> int:
    """Idade completa em anos na data de referência."""
    anos = referencia.year - nascimento.year
    if (referencia.month, referencia.day) < (nascimento.month, nascimento.day):
        anos -= 1
    return anos
