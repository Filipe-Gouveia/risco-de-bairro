"""Validação e limpeza dos arquivos enviados (RNF016 e RS007).

Cada formato aceito é uma subclasse de `TipoDeArquivo`. A classe base define o
contrato (reconhecer o conteúdo e limpar os metadados) e cada subclasse o
implementa do seu jeito. O `ValidadorDeArquivos` trabalha apenas com a classe
base, sem saber qual formato concreto está tratando (polimorfismo).
"""

from __future__ import annotations

import io
import struct
from abc import ABC, abstractmethod
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

from core.exceptions import ArquivoInvalido

MB = 1024 * 1024


@dataclass(frozen=True)
class ArquivoValidado:
    """Resultado da validação: conteúdo já limpo, pronto para gravar."""

    conteudo: bytes
    extensao: str
    categoria: str
    nome_original: str

    @property
    def tamanho(self) -> int:
        return len(self.conteudo)


class TipoDeArquivo(ABC):
    """Contrato comum aos formatos de arquivo aceitos pelo sistema."""

    extensao: str = ""
    categoria: str = ""
    descricao: str = ""

    def __init__(self, tamanho_maximo_mb: int):
        self._tamanho_maximo = tamanho_maximo_mb * MB

    @property
    def tamanho_maximo(self) -> int:
        return self._tamanho_maximo

    def cabe_no_limite(self, tamanho: int) -> bool:
        return 0 < tamanho <= self._tamanho_maximo

    @abstractmethod
    def reconhece(self, cabecalho: bytes) -> bool:
        """Indica se os primeiros bytes do arquivo correspondem a este formato."""

    def limpar(self, conteudo: bytes) -> bytes:
        """Remove metadados. Por padrão, o conteúdo é mantido como está."""
        return conteudo


class Imagem(TipoDeArquivo):
    """Base das imagens: reabre o arquivo e grava de novo, sem EXIF nem GPS."""

    categoria = "IMAGEM"
    formato_pillow = ""

    def limpar(self, conteudo: bytes) -> bytes:
        try:
            with Image.open(io.BytesIO(conteudo)) as original:
                original.load()
                # Aplica a rotação indicada no EXIF antes de descartá-lo, para a foto não ficar deitada.
                imagem = self._preparar(ImageOps.exif_transpose(original))
                saida = io.BytesIO()
                imagem.save(saida, format=self.formato_pillow, **self._opcoes_de_gravacao())
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            raise ArquivoInvalido("A imagem está corrompida ou não pôde ser lida.") from exc
        return saida.getvalue()

    def _preparar(self, imagem: Image.Image) -> Image.Image:
        return imagem

    def _opcoes_de_gravacao(self) -> dict:
        return {}


class ImagemJpeg(Imagem):
    extensao = "jpg"
    descricao = "JPG"
    formato_pillow = "JPEG"

    def reconhece(self, cabecalho: bytes) -> bool:
        return cabecalho.startswith(b"\xff\xd8\xff")

    def _preparar(self, imagem: Image.Image) -> Image.Image:
        # JPEG não aceita transparência.
        return imagem if imagem.mode in ("RGB", "L") else imagem.convert("RGB")

    def _opcoes_de_gravacao(self) -> dict:
        return {"quality": 90, "exif": b""}


class ImagemPng(Imagem):
    extensao = "png"
    descricao = "PNG"
    formato_pillow = "PNG"

    def reconhece(self, cabecalho: bytes) -> bool:
        return cabecalho.startswith(b"\x89PNG\r\n\x1a\n")


class DocumentoPdf(TipoDeArquivo):
    extensao = "pdf"
    categoria = "PDF"
    descricao = "PDF"

    def reconhece(self, cabecalho: bytes) -> bool:
        return cabecalho.startswith(b"%PDF-")


class VideoMp4(TipoDeArquivo):
    """Vídeo MP4. Os metadados ficam nas caixas `udta`, `meta` e `uuid`.

    Para não alterar a posição dos dados do vídeo, cada caixa de metadados é
    transformada em uma caixa `free` (espaço vazio) do mesmo tamanho, com o conteúdo zerado.
    """

    extensao = "mp4"
    categoria = "VIDEO"
    descricao = "MP4"
    _CAIXAS_DE_METADADOS = {b"udta", b"meta", b"uuid"}
    _CAIXAS_CONTEINER = {b"moov", b"trak"}

    def reconhece(self, cabecalho: bytes) -> bool:
        return len(cabecalho) >= 12 and cabecalho[4:8] == b"ftyp"

    def limpar(self, conteudo: bytes) -> bytes:
        dados = bytearray(conteudo)
        try:
            self._limpar_caixas(dados, 0, len(dados), nivel=0)
        except (struct.error, ValueError) as exc:
            raise ArquivoInvalido("O vídeo está corrompido ou não pôde ser lido.") from exc
        return bytes(dados)

    def _limpar_caixas(self, dados: bytearray, inicio: int, fim: int, nivel: int) -> None:
        posicao = inicio
        while posicao + 8 <= fim:
            tamanho, tipo = struct.unpack(">I4s", dados[posicao : posicao + 8])
            cabecalho = 8
            if tamanho == 1:
                tamanho = struct.unpack(">Q", dados[posicao + 8 : posicao + 16])[0]
                cabecalho = 16
            elif tamanho == 0:
                tamanho = fim - posicao
            if tamanho < cabecalho or posicao + tamanho > fim:
                raise ValueError("Caixa MP4 com tamanho inválido.")
            if tipo in self._CAIXAS_DE_METADADOS and (nivel > 0 or tipo != b"udta"):
                dados[posicao + 4 : posicao + 8] = b"free"
                dados[posicao + cabecalho : posicao + tamanho] = bytes(tamanho - cabecalho)
            elif tipo in self._CAIXAS_CONTEINER:
                self._limpar_caixas(dados, posicao + cabecalho, posicao + tamanho, nivel + 1)
            posicao += tamanho


class ValidadorDeArquivos:
    """Confere o tipo pelo conteúdo real, o tamanho e limpa os metadados.

    Recebe a lista de formatos permitidos, o que permite reaproveitar a mesma
    classe para a foto de perfil e para as evidências (composição).
    """

    def __init__(self, tipos: list[TipoDeArquivo], mensagem_formatos: str):
        self._tipos = list(tipos)
        self._mensagem_formatos = mensagem_formatos

    def validar(self, arquivo) -> ArquivoValidado:
        """`arquivo` é qualquer objeto com `read()`, `name` e `size` (como o UploadedFile)."""
        nome = _nome_seguro(getattr(arquivo, "name", "") or "arquivo")
        arquivo.seek(0)
        conteudo = arquivo.read()
        tipo = self._identificar(conteudo[:32])
        if tipo is None:
            raise ArquivoInvalido(f"“{nome}” não é um arquivo permitido. Envie {self._mensagem_formatos}.")
        if not tipo.cabe_no_limite(len(conteudo)):
            limite = tipo.tamanho_maximo // MB
            raise ArquivoInvalido(f"“{nome}” ultrapassa o limite de {limite} MB para arquivos {tipo.descricao}.")
        return ArquivoValidado(
            conteudo=tipo.limpar(conteudo),
            extensao=tipo.extensao,
            categoria=tipo.categoria,
            nome_original=nome,
        )

    def _identificar(self, cabecalho: bytes) -> TipoDeArquivo | None:
        return next((tipo for tipo in self._tipos if tipo.reconhece(cabecalho)), None)


def _nome_seguro(nome: str) -> str:
    """Mantém só o nome do arquivo, sem caminho e com no máximo 120 caracteres."""
    nome = nome.replace("\\", "/").rsplit("/", 1)[-1].strip()
    return "".join(c for c in nome if c.isprintable())[:120] or "arquivo"


def validador_de_foto() -> ValidadorDeArquivos:
    """Foto de perfil: JPG ou PNG com até 15 MB (RF001 ⁸)."""
    return ValidadorDeArquivos([ImagemJpeg(15), ImagemPng(15)], "uma imagem JPG ou PNG de até 15 MB")


def validador_de_evidencia() -> ValidadorDeArquivos:
    """Evidências: JPG, PNG e PDF com até 15 MB e MP4 com até 45 MB (RF004 ⁴)."""
    return ValidadorDeArquivos(
        [ImagemJpeg(15), ImagemPng(15), DocumentoPdf(15), VideoMp4(45)],
        "JPG, PNG ou PDF de até 15 MB, ou MP4 de até 45 MB",
    )
