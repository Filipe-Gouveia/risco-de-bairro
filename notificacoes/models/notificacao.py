import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from ocorrencias.models import Ocorrencia, Risco


class TipoNotificacao(models.TextChoices):
    STATUS = "STATUS", "Atualização da sua ocorrência"
    ALERTA = "ALERTA", "Alerta"


class CriterioAlerta(models.TextChoices):
    RAIO = "RAIO", "Residências em até 500 m"
    BAIRRO = "BAIRRO", "Moradores do mesmo bairro"


class Alerta(models.Model):
    """Alerta de risco emitido pela Central (RF009). Não pode ser alterado depois de enviado."""

    ocorrencia = models.ForeignKey(Ocorrencia, on_delete=models.CASCADE, related_name="alertas")
    emitido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    mensagem = models.CharField(max_length=280)
    risco = models.CharField(max_length=5, choices=Risco.choices)
    criterio = models.CharField(max_length=6, choices=CriterioAlerta.choices)
    # Só o nome da rua, sem número nem referência (RNF008 e RS008 ²).
    logradouro = models.CharField(max_length=150)
    total_destinatarios = models.PositiveIntegerField(default=0)
    emitido_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "alerta"
        ordering = ["-emitido_em"]
        constraints = [
            models.CheckConstraint(condition=Q(criterio__in=CriterioAlerta.values), name="ck_alerta_criterio"),
            models.CheckConstraint(condition=Q(risco__in=Risco.values), name="ck_alerta_risco"),
        ]

    def __str__(self):
        return f"Alerta {self.ocorrencia_id}"


class Notificacao(models.Model):
    """Notificação no aplicativo (RF009 ⁵). Mantida por 1 semana (RNF007)."""

    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    destinatario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notificacoes")
    tipo = models.CharField(max_length=6, choices=TipoNotificacao.choices)
    ocorrencia = models.ForeignKey(Ocorrencia, on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    alerta = models.ForeignKey(Alerta, on_delete=models.CASCADE, null=True, blank=True, related_name="notificacoes")
    mensagem = models.CharField(max_length=280)
    risco = models.CharField(max_length=5, choices=Risco.choices, blank=True)
    status_novo = models.CharField(max_length=15, blank=True)
    lida = models.BooleanField(default=False)
    lida_em = models.DateTimeField(null=True, blank=True)
    enviada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notificacao"
        ordering = ["-enviada_em", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(tipo__in=TipoNotificacao.values), name="ck_notificacao_tipo"),
            models.CheckConstraint(
                condition=Q(tipo="STATUS", ocorrencia__isnull=False) | Q(tipo="ALERTA", alerta__isnull=False),
                name="ck_notificacao_origem",
            ),
            models.CheckConstraint(
                condition=Q(lida=False, lida_em__isnull=True) | Q(lida=True, lida_em__isnull=False),
                name="ck_notificacao_leitura",
            ),
        ]

    def __str__(self):
        return f"{self.tipo} para {self.destinatario_id}"
