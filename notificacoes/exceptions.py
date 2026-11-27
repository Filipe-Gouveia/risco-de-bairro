from core.exceptions import ErroDeDominio, RecursoNaoEncontrado


class NotificacaoNaoEncontrada(RecursoNaoEncontrado):
    mensagem_padrao = "Notificação não encontrada."


class AlertaInvalido(ErroDeDominio):
    pass
