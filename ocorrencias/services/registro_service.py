from dataclasses import dataclass

from django.core.files.base import ContentFile
from django.db import transaction

from core.dominio.arquivos import ArquivoValidado, validador_de_evidencia
from core.dominio.coordenada import Coordenada
from ocorrencias.exceptions import DadosDaOcorrenciaInvalidos
from ocorrencias.models import (
    Evidencia,
    Ocorrencia,
    OrigemLocal,
    RegistroHistorico,
    StatusOcorrencia,
    TipoHistorico,
    TipoOcorrencia,
)

LIMITE_DE_EVIDENCIAS = 5
LIMITE_DA_DESCRICAO = 1000


@dataclass
class DadosOcorrencia:
    tipo: str
    descricao: str
    origem_local: str
    logradouro: str = ""
    numero: str = ""
    bairro: str = ""
    ponto_referencia: str = ""
    latitude: float | None = None
    longitude: float | None = None


class RegistroOcorrenciaService:
    """Registro da ocorrência pelo morador (RF004)."""

    @classmethod
    def registrar(cls, morador, dados: DadosOcorrencia, arquivos=None) -> Ocorrencia:
        arquivos = list(arquivos or [])
        cls._validar(dados, arquivos)
        local = cls._local(morador, dados)
        coordenada = cls._coordenada(dados)
        if coordenada is None and dados.origem_local == OrigemLocal.RESIDENCIA:
            # O marcador começa no endereço cadastrado; usa as coordenadas já conhecidas da residência.
            coordenada = Coordenada.ou_nada(morador.residencia_latitude, morador.residencia_longitude)
        # Os arquivos são validados e limpos antes de abrir a transação (RS007).
        validador = validador_de_evidencia()
        evidencias = [validador.validar(arquivo) for arquivo in arquivos]

        salvos = []
        try:
            # Ocorrência, evidências e histórico são gravados juntos: sem registros parciais (RNF009).
            with transaction.atomic():
                ocorrencia = Ocorrencia(
                    morador=morador,
                    tipo=dados.tipo,
                    descricao=dados.descricao.strip(),
                    status=StatusOcorrencia.REGISTRADA,
                    origem_local=dados.origem_local,
                    latitude=coordenada.como_decimais()[0] if coordenada else None,
                    longitude=coordenada.como_decimais()[1] if coordenada else None,
                    **local,
                )
                ocorrencia.save()
                # O protocolo é preenchido pelo gatilho do banco no INSERT.
                ocorrencia.refresh_from_db(fields=["protocolo"])
                for arquivo in evidencias:
                    salvos.append(cls._gravar_evidencia(ocorrencia, arquivo))
                RegistroHistorico.objects.create(
                    ocorrencia=ocorrencia, tipo=TipoHistorico.REGISTRO, campo="status",
                    valor_novo=StatusOcorrencia.REGISTRADA, responsavel=None,
                )
        except Exception:
            for evidencia in salvos:
                evidencia.arquivo.delete(save=False)
            raise
        return ocorrencia

    @staticmethod
    def _validar(dados: DadosOcorrencia, arquivos: list) -> None:
        if dados.tipo not in TipoOcorrencia.values:
            raise DadosDaOcorrenciaInvalidos("Selecione o tipo de ocorrência.", campo="tipo")
        descricao = (dados.descricao or "").strip()
        if not descricao:
            raise DadosDaOcorrenciaInvalidos("Descreva a situação.", campo="descricao")
        if len(descricao) > LIMITE_DA_DESCRICAO:
            raise DadosDaOcorrenciaInvalidos("A descrição pode ter no máximo 1.000 caracteres.", campo="descricao")
        if dados.origem_local not in OrigemLocal.values:
            raise DadosDaOcorrenciaInvalidos("Informe a localização.", campo="origem_local")
        if len(arquivos) > LIMITE_DE_EVIDENCIAS:
            raise DadosDaOcorrenciaInvalidos("Envie no máximo 5 arquivos.", campo="evidencias")

    @staticmethod
    def _local(morador, dados: DadosOcorrencia) -> dict:
        """Endereço em texto da ocorrência (RF004 ² e ¹⁰)."""
        if dados.origem_local == OrigemLocal.RESIDENCIA:
            # O endereço cadastrado vem do servidor, não do formulário.
            return {"logradouro": morador.logradouro, "numero": morador.numero, "bairro": morador.bairro,
                    "ponto_referencia": dados.ponto_referencia.strip()}
        local = {
            "logradouro": dados.logradouro.strip(),
            "numero": dados.numero.strip(),
            "bairro": dados.bairro.strip(),
            "ponto_referencia": dados.ponto_referencia.strip(),
        }
        obrigatorios = {"logradouro": "o logradouro", "bairro": "o bairro"}
        if dados.origem_local == OrigemLocal.OUTRO:
            obrigatorios["ponto_referencia"] = "o ponto de referência"
        for campo, nome in obrigatorios.items():
            if not local[campo]:
                raise DadosDaOcorrenciaInvalidos(f"Informe {nome} do local da ocorrência.", campo=campo)
        return local

    @staticmethod
    def _coordenada(dados: DadosOcorrencia) -> Coordenada | None:
        # Sem coordenadas, a ocorrência é registrada só com o endereço em texto (RF004 ¹⁰).
        try:
            return Coordenada.ou_nada(dados.latitude, dados.longitude)
        except ValueError as exc:
            raise DadosDaOcorrenciaInvalidos("A localização do mapa é inválida.", campo="origem_local") from exc

    @staticmethod
    def _gravar_evidencia(ocorrencia: Ocorrencia, arquivo: ArquivoValidado) -> Evidencia:
        evidencia = Evidencia(
            ocorrencia=ocorrencia,
            categoria=arquivo.categoria,
            nome_original=arquivo.nome_original,
            tamanho_bytes=arquivo.tamanho,
        )
        evidencia.arquivo.save(f"evidencia.{arquivo.extensao}", ContentFile(arquivo.conteudo), save=False)
        evidencia.save()
        return evidencia
