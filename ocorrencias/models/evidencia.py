import uuid

from django.db import models
from django.db.models import Q

from .escolhas import CategoriaEvidencia
from .ocorrencia import Ocorrencia

MB = 1024 * 1024


def caminho_da_evidencia(instancia, nome_arquivo):
    extensao = nome_arquivo.rsplit(".", 1)[-1].lower()
    return f"evidencias/{uuid.uuid4().hex}.{extensao}"


class Evidencia(models.Model):
    """Arquivo enviado com a ocorrência (RF004 ⁴). No máximo 5 por ocorrência (gatilho no banco)."""

    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    ocorrencia = models.ForeignKey(Ocorrencia, on_delete=models.CASCADE, related_name="evidencias")
    arquivo = models.FileField(upload_to=caminho_da_evidencia, max_length=200)
    categoria = models.CharField(max_length=10, choices=CategoriaEvidencia.choices)
    nome_original = models.CharField(max_length=120)
    tamanho_bytes = models.PositiveIntegerField()
    enviada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "evidencia"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=(Q(categoria="VIDEO") & Q(tamanho_bytes__gt=0, tamanho_bytes__lte=45 * MB))
                | (Q(categoria__in=["IMAGEM", "PDF"]) & Q(tamanho_bytes__gt=0, tamanho_bytes__lte=15 * MB)),
                name="ck_evidencia_tamanho_por_categoria",
            ),
        ]

    def __str__(self):
        return self.nome_original
