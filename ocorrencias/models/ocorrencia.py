import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Length
from django.utils import timezone

from .escolhas import OrigemLocal, StatusOcorrencia, TipoOcorrencia

models.TextField.register_lookup(Length)


class Ocorrencia(models.Model):
    """Ocorrência registrada pelo morador (RF004).

    O protocolo é gerado pelo gatilho `trg_ocorrencia_protocolo` do banco, em sequência (RF004 ⁶).
    O `codigo` (UUID) é o identificador usado nos endereços das páginas (RS005 ²).
    """

    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    protocolo = models.CharField(max_length=20, unique=True, editable=False, default="")
    morador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ocorrencias")
    tipo = models.CharField(max_length=20, choices=TipoOcorrencia.choices)
    descricao = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=StatusOcorrencia.choices, default=StatusOcorrencia.REGISTRADA)
    origem_local = models.CharField(max_length=12, choices=OrigemLocal.choices)
    logradouro = models.CharField(max_length=150)
    numero = models.CharField(max_length=10, blank=True)
    bairro = models.CharField(max_length=80)
    ponto_referencia = models.CharField(max_length=150, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    registrada_em = models.DateTimeField(default=timezone.now, editable=False)
    status_atualizado_em = models.DateTimeField(default=timezone.now)
    # Preenchido quando os detalhes são eliminados após 3 meses (RF004, RF012 ⁶ e RNF007).
    dados_eliminados_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "ocorrencia"
        ordering = ["-registrada_em", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(tipo__in=TipoOcorrencia.values), name="ck_ocorrencia_tipo"),
            models.CheckConstraint(condition=Q(status__in=StatusOcorrencia.values), name="ck_ocorrencia_status"),
            models.CheckConstraint(condition=Q(origem_local__in=OrigemLocal.values), name="ck_ocorrencia_origem_local"),
            models.CheckConstraint(
                condition=Q(dados_eliminados_em__isnull=False)
                | (Q(descricao__isnull=False) & Q(descricao__length__lte=1000) & ~Q(descricao__regex=r"^\s*$")),
                name="ck_ocorrencia_descricao",
            ),
            models.CheckConstraint(
                condition=Q(latitude__isnull=True, longitude__isnull=True)
                | Q(latitude__gte=-90, latitude__lte=90, longitude__gte=-180, longitude__lte=180),
                name="ck_ocorrencia_coordenadas",
            ),
            models.CheckConstraint(condition=~Q(logradouro="") & ~Q(bairro=""), name="ck_ocorrencia_local_texto"),
            models.CheckConstraint(
                condition=Q(status_atualizado_em__gte=models.F("registrada_em")), name="ck_ocorrencia_datas"
            ),
        ]

    def __str__(self):
        return self.protocolo or str(self.codigo)

    @property
    def endereco_texto(self) -> str:
        endereco = f"{self.logradouro}, {self.numero}" if self.numero else self.logradouro
        return f"{endereco} · {self.bairro}"

    @property
    def tem_coordenadas(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def detalhes_eliminados(self) -> bool:
        return self.dados_eliminados_em is not None
