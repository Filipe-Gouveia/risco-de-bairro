from django.conf import settings
from django.db import models


class Evento(models.TextChoices):
    LOGIN_SUCESSO = "LOGIN_SUCESSO", "Acesso realizado"
    LOGIN_FALHA = "LOGIN_FALHA", "Acesso recusado"
    LOGIN_BLOQUEADO = "LOGIN_BLOQUEADO", "Acesso impedido por excesso de tentativas"
    CADASTRO_BLOQUEADO = "CADASTRO_BLOQUEADO", "Cadastro impedido por excesso de tentativas"
    SAIDA = "SAIDA", "Saída do sistema"
    ACESSO_NEGADO = "ACESSO_NEGADO", "Acesso negado por falta de permissão"
    CONTA_CENTRAL_CRIADA = "CONTA_CENTRAL_CRIADA", "Conta da Central criada"
    CONTA_ALTERADA = "CONTA_ALTERADA", "Dados de conta alterados pela Central"
    SITUACAO_ALTERADA = "SITUACAO_ALTERADA", "Situação de conta alterada"
    SENHA_ALTERADA = "SENHA_ALTERADA", "Senha alterada"


class Resultado(models.TextChoices):
    SUCESSO = "SUCESSO", "Sucesso"
    FALHA = "FALHA", "Falha"
    NEGADO = "NEGADO", "Negado"


class RegistroAuditoria(models.Model):
    """Evento de segurança (RNF004). Guarda só a ocorrência do evento, sem senhas nem dados alterados."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    perfil = models.CharField(max_length=10, blank=True)
    evento = models.CharField(max_length=30, choices=Evento.choices)
    resultado = models.CharField(max_length=10, choices=Resultado.choices)
    detalhe = models.CharField(max_length=300, blank=True)
    origem = models.CharField(max_length=45, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "registro_auditoria"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.evento} ({self.resultado})"
