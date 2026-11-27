def notificacoes_nao_lidas(request):
    """Quantidade de notificações não lidas, para o selo do menu (RF009 ⁶)."""
    usuario = getattr(request, "user", None)
    if usuario is None or not usuario.is_authenticated:
        return {}
    from notificacoes.services import NotificacaoService

    return {"total_nao_lidas": lambda: NotificacaoService.contar_nao_lidas(usuario)}
