from core.exceptions import ErroDeDominio, RecursoNaoEncontrado


class CredenciaisInvalidas(ErroDeDominio):
    # Mensagem genérica, sem revelar se a conta existe (RF002 ⁴).
    mensagem_padrao = "CPF/e-mail ou senha inválidos."


class MuitasTentativas(ErroDeDominio):
    # Igual para contas existentes e inexistentes (RS001 ²).
    mensagem_padrao = "Muitas tentativas. Tente novamente mais tarde."


class DadoJaCadastrado(ErroDeDominio):
    """CPF ou e-mail já usado por outra conta (RF001 ⁹ e ¹¹)."""


class DadoInvalido(ErroDeDominio):
    """Valor que não atende às regras do RF001 (idade, CPF, senha etc.)."""


class SenhaAtualIncorreta(ErroDeDominio):
    mensagem_padrao = "A senha atual está incorreta."

    def __init__(self):
        super().__init__(campo="senha_atual")


class UsuarioNaoEncontrado(RecursoNaoEncontrado):
    mensagem_padrao = "Usuário não encontrado."


class OperacaoNaoPermitida(ErroDeDominio):
    """Ação proibida pelas regras do RF011, como inativar a própria conta."""
