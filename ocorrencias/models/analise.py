from django.conf import settings
from django.db import models
from django.db.models import Q

from .escolhas import Risco
from .ocorrencia import Ocorrencia


class Analise(models.Model):
    """Análise e classificação de risco feita pela Central (RF008)."""

    ocorrencia = models.OneToOneField(Ocorrencia, on_delete=models.CASCADE, related_name="analise")
    risco = models.CharField(max_length=5, choices=Risco.choices)
    # Uso interno da Central: nunca é exibido ao morador (RF008 ²).
    observacoes = models.TextField(blank=True)
    verificacao_adicional = models.BooleanField(default=False)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    analisada_em = models.DateTimeField()

    class Meta:
        db_table = "analise_ocorrencia"
        constraints = [
            models.CheckConstraint(condition=Q(risco__in=Risco.values), name="ck_analise_risco"),
            models.CheckConstraint(condition=Q(observacoes__length__lte=2000), name="ck_analise_observacoes_tamanho"),
        ]

    def __str__(self):
        return f"Análise de {self.ocorrencia_id}"
