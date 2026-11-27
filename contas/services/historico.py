from contas.models import HistoricoConta, OperacaoConta


def aplicar_alteracoes(usuario, novos: dict, *, responsavel, operacao=OperacaoConta.ALTERACAO) -> set[str]:
    """Altera os campos do usuário e grava cada mudança no histórico da conta.

    Guarda quem alterou, o campo, o valor anterior e o novo (RF003 e RF011). Não salva o usuário:
    quem chama decide o momento, dentro da sua transação.
    """
    alterados = set()
    for campo, valor in novos.items():
        anterior = getattr(usuario, campo)
        if anterior == valor or (not anterior and not valor):
            continue
        setattr(usuario, campo, valor)
        alterados.add(campo)
        HistoricoConta.objects.create(
            usuario=usuario,
            responsavel=responsavel,
            operacao=operacao,
            campo=campo,
            valor_anterior="" if anterior is None else str(anterior),
            valor_novo="" if valor is None else str(valor),
        )
    return alterados
