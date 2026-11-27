from django.conf import settings
from django.db import models
from django.db.models import Q

from .escolhas import TipoHistorico
from .ocorrencia import Ocorrencia


class RegistroHistorico(models.Model):
    """Histórico da ocorrência: quem fez, o quê, valores anterior e novo, data e hora (RNF009).

    Não pode ser alterado nem excluído pelos usuários: o banco bloqueia UPDATE e só permite
    DELETE pelo procedimento de retenção, após o prazo (gatilho `trg_historico_imutavel`).
    """

    ocorrencia = models.ForeignKey(Ocorrencia, on_delete=models.CASCADE, related_name="historico")
    tipo = models.CharField(max_length=10, choices=TipoHistorico.choices)
    campo = models.CharField(max_length=40, blank=True)
    valor_anterior = models.TextField(blank=True)
    valor_novo = models.TextField(blank=True)
    # Observação pública da mudança de status, exibida ao morador (RF010 ⁴).
    observacao = models.CharField(max_length=500, blank=True)
    justificativa = models.TextField(blank=True)
    # Vazio quando a ação foi do sistema, como o status inicial “Registrada”.
    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "historico_ocorrencia"
        ordering = ["-criado_em", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(tipo__in=TipoHistorico.values), name="ck_historico_tipo"),
            models.CheckConstraint(
                condition=Q(justificativa__length__lte=1000), name="ck_historico_justificativa_tamanho"
            ),
        ]

    def __str__(self):
        return f"{self.tipo} {self.campo}"
