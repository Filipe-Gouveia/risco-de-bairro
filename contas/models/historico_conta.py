from django.conf import settings
from django.db import models


class OperacaoConta(models.TextChoices):
    CADASTRO = "CADASTRO", "Cadastro"
    ALTERACAO = "ALTERACAO", "Alteração de dados"
    SENHA = "SENHA", "Alteração de senha"
    SITUACAO = "SITUACAO", "Alteração de situação"
    CRIACAO_CENTRAL = "CRIACAO_CENTRAL", "Criação de conta da Central"


class HistoricoConta(models.Model):
    """Histórico das alterações de uma conta: quem, o quê, valor anterior e novo (RF001, RF003, RF011)."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="historico")
    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="alteracoes_realizadas"
    )
    operacao = models.CharField(max_length=20, choices=OperacaoConta.choices)
    campo = models.CharField(max_length=40, blank=True)
    valor_anterior = models.TextField(blank=True)
    valor_novo = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "historico_conta"
        ordering = ["-criado_em", "-id"]

    def __str__(self):
        return f"{self.get_operacao_display()} – {self.campo}"
