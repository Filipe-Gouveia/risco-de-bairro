from django.db import models


class TipoTentativa(models.TextChoices):
    LOGIN = "LOGIN", "Acesso"
    CADASTRO = "CADASTRO", "Cadastro"


class TentativaAcesso(models.Model):
    """Tentativas usadas no limite contra abusos (RS001 e RS002).

    O CPF ou e-mail digitado é guardado apenas como resumo SHA-256, para que esta
    tabela técnica não contenha dados pessoais legíveis (RS011 ⁵).
    """

    tipo = models.CharField(max_length=10, choices=TipoTentativa.choices)
    identificador_hash = models.CharField(max_length=64, blank=True)
    origem = models.CharField(max_length=45, blank=True)
    sucesso = models.BooleanField()
    criado_em = models.DateTimeField(auto_now_add=True, db_index=False)

    class Meta:
        db_table = "tentativa_acesso"
        indexes = [
            models.Index(fields=["tipo", "identificador_hash", "criado_em"], name="ix_tentativa_identificador"),
            models.Index(fields=["tipo", "origem", "criado_em"], name="ix_tentativa_origem"),
        ]

    def __str__(self):
        return f"{self.tipo} {'ok' if self.sucesso else 'falha'}"
