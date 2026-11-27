"""Exceção base das regras de negócio.

Todas as exceções de domínio dos apps herdam de `ErroDeDominio`. A view captura a
classe base e decide a resposta (mensagem, erro no campo do formulário ou 404),
sem precisar conhecer cada exceção concreta.
"""


class ErroDeDominio(Exception):
    """Falha prevista de uma regra de negócio."""

    mensagem_padrao = "Não foi possível concluir a operação."

    def __init__(self, mensagem: str | None = None, *, campo: str | None = None):
        self.mensagem = mensagem or self.mensagem_padrao
        # Quando informado, indica o campo do formulário que precisa ser corrigido.
        self.campo = campo
        super().__init__(self.mensagem)


class RecursoNaoEncontrado(ErroDeDominio):
    """O registro não existe ou o usuário não tem direito a ele (a view responde 404)."""

    mensagem_padrao = "Registro não encontrado."


class ArquivoInvalido(ErroDeDominio):
    """O arquivo enviado não tem formato, tamanho ou conteúdo permitido (RNF016 e RS007)."""

    mensagem_padrao = "Arquivo não permitido."
