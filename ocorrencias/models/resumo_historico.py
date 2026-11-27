from django.db import models


class ResumoHistorico(models.Model):
    """Linha da visão `vw_historico_ocorrencias`, criada no banco pelo script SQL (RF012).

    `managed = False`: o Django só lê a visão, sem criá-la nem alterá-la.
    """

    id = models.BigIntegerField(primary_key=True)
    codigo = models.UUIDField()
    protocolo = models.CharField(max_length=20)
    tipo = models.CharField(max_length=20)
    registrada_em = models.DateTimeField()
    local = models.CharField(max_length=300)
    logradouro = models.CharField(max_length=150)
    bairro = models.CharField(max_length=80)
    morador_nome = models.CharField(max_length=150)
    risco = models.CharField(max_length=5, null=True)
    status = models.CharField(max_length=15, null=True)
    resultado = models.TextField(null=True)
    ultima_alteracao_em = models.DateTimeField(null=True)
    ultima_alteracao_por = models.CharField(max_length=150, null=True)
    detalhes_eliminados = models.BooleanField()

    class Meta:
        managed = False
        db_table = "vw_historico_ocorrencias"
        ordering = ["-registrada_em"]
