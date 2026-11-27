from django.db import models


class TipoOcorrencia(models.TextChoices):
    FURTO = "FURTO", "Furto"
    ROUBO = "ROUBO", "Roubo"
    VIOLENCIA = "VIOLENCIA", "Violência"
    ACIDENTE = "ACIDENTE", "Acidente"
    PESSOA_DESAPARECIDA = "PESSOA_DESAPARECIDA", "Pessoa desaparecida"
    INCENDIO = "INCENDIO", "Incêndio"
    SITUACAO_SUSPEITA = "SITUACAO_SUSPEITA", "Situação suspeita"
    OUTROS = "OUTROS", "Outros"


class StatusOcorrencia(models.TextChoices):
    REGISTRADA = "REGISTRADA", "Registrada"
    EM_ANALISE = "EM_ANALISE", "Em análise"
    EM_ATENDIMENTO = "EM_ATENDIMENTO", "Em atendimento"
    ENCERRADA = "ENCERRADA", "Encerrada"


class Risco(models.TextChoices):
    BAIXO = "BAIXO", "Baixo"
    MEDIO = "MEDIO", "Médio"
    ALTO = "ALTO", "Alto"


class OrigemLocal(models.TextChoices):
    RESIDENCIA = "RESIDENCIA", "Endereço cadastrado"
    DISPOSITIVO = "DISPOSITIVO", "Localização do dispositivo"
    MAPA = "MAPA", "Marcador ajustado no mapa"
    OUTRO = "OUTRO", "Outro local"


class CategoriaEvidencia(models.TextChoices):
    IMAGEM = "IMAGEM", "Imagem"
    PDF = "PDF", "Documento PDF"
    VIDEO = "VIDEO", "Vídeo"


class TipoHistorico(models.TextChoices):
    REGISTRO = "REGISTRO", "Registro"
    STATUS = "STATUS", "Status"
    ANALISE = "ANALISE", "Análise"
    DENUNCIA = "DENUNCIA", "Denúncia falsa"


class SituacaoDenuncia(models.TextChoices):
    NAO_ANALISADA = "NAO_ANALISADA", "Não analisada"
    EM_ANALISE = "EM_ANALISE", "Em análise"
    CONFIRMADA = "CONFIRMADA", "Confirmada como falsa"
    NAO_CARACTERIZADA = "NAO_CARACTERIZADA", "Não caracterizada como falsa"
