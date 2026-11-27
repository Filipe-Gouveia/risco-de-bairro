from django.conf import settings
from django.db import models
from django.db.models import Q

from .escolhas import SituacaoDenuncia
from .ocorrencia import Ocorrencia

SITUACOES_CONCLUSIVAS = [SituacaoDenuncia.CONFIRMADA, SituacaoDenuncia.NAO_CARACTERIZADA]


class DenunciaFalsa(models.Model):
    """Análise de possível denúncia falsa (RF013). Não pode ser excluída (gatilho no banco)."""

    ocorrencia = models.OneToOneField(Ocorrencia, on_delete=models.PROTECT, related_name="denuncia")
    motivo = models.TextField()
    situacao = models.CharField(max_length=20, choices=SituacaoDenuncia.choices, default=SituacaoDenuncia.NAO_ANALISADA)
    justificativa = models.TextField(blank=True)
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    registrada_em = models.DateTimeField(auto_now_add=True)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    atualizada_em = models.DateTimeField()
    concluida_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "denuncia_falsa"
        ordering = ["-atualizada_em"]
        constraints = [
            models.CheckConstraint(condition=Q(situacao__in=SituacaoDenuncia.values), name="ck_denuncia_situacao"),
            models.CheckConstraint(
                condition=Q(motivo__length__lte=1000) & ~Q(motivo__regex=r"^\s*$"), name="ck_denuncia_motivo"
            ),
            models.CheckConstraint(condition=Q(justificativa__length__lte=2000), name="ck_denuncia_justificativa_tamanho"),
            models.CheckConstraint(
                condition=~Q(situacao__in=SITUACOES_CONCLUSIVAS)
                | (~Q(justificativa__regex=r"^\s*$") & Q(concluida_em__isnull=False)),
                name="ck_denuncia_conclusao_justificada",
            ),
        ]

    def __str__(self):
        return f"Denúncia {self.ocorrencia_id}"

    @property
    def concluida(self) -> bool:
        return self.situacao in SITUACOES_CONCLUSIVAS
