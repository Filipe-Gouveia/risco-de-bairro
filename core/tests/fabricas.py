"""Funções que criam dados fictícios para os testes, sempre pelos services (RS011 ³)."""

import io
import random
from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from contas.models import Perfil, Usuario
from contas.services import CadastroService, DadosMorador, Endereco
from ocorrencias.services import DadosOcorrencia, RegistroOcorrenciaService

SENHA = "senha1234"
_contador = {"n": 100}


def gerar_cpf(semente: int | None = None) -> str:
    if semente is None:
        _contador["n"] += 1
        semente = _contador["n"]
    aleatorio = random.Random(semente)
    base = [aleatorio.randint(0, 9) for _ in range(9)]
    for _ in range(2):
        soma = sum(d * p for d, p in zip(base, range(len(base) + 1, 1, -1), strict=True))
        resto = (soma * 10) % 11
        base.append(0 if resto == 10 else resto)
    return "".join(map(str, base))


def imagem(nome: str = "foto.png", formato: str = "PNG", exif: bytes | None = None) -> SimpleUploadedFile:
    saida = io.BytesIO()
    opcoes = {"exif": exif} if exif else {}
    Image.new("RGB", (32, 32), "blue").save(saida, formato, **opcoes)
    tipo = "image/png" if formato == "PNG" else "image/jpeg"
    return SimpleUploadedFile(nome, saida.getvalue(), content_type=tipo)


def criar_morador(nome: str = "Maria Teste", *, email: str | None = None, cpf: str | None = None,
                  logradouro: str = "Rua das Acácias", bairro: str = "Jardim das Palmeiras",
                  coordenadas: tuple[float, float] | None = None) -> Usuario:
    cpf = cpf or gerar_cpf()
    morador = CadastroService.cadastrar_morador(
        DadosMorador(
            nome=nome, cpf=cpf, email=email or f"{cpf}@teste.com", telefone="82988881234",
            data_nascimento=date(1990, 5, 20), sexo="FEMININO", senha=SENHA,
            endereco=Endereco(cep="57000000", logradouro=logradouro, numero="10", complemento="", bairro=bairro,
                              cidade="Maceió", uf="AL"),
        ),
        foto=imagem(),
    )
    if coordenadas is not None:
        morador.residencia_latitude, morador.residencia_longitude = coordenadas
        morador.save(update_fields=["residencia_latitude", "residencia_longitude"])
    return morador


def criar_central(nome: str = "Rodrigo Central", email: str | None = None) -> Usuario:
    cpf = gerar_cpf()
    usuario = Usuario.objects.create_user(cpf=cpf, email=email or f"{cpf}@central.com", nome=nome,
                                          password=SENHA, perfil=Perfil.CENTRAL, telefone="82988880000")
    return usuario


def criar_ocorrencia(morador: Usuario, *, tipo: str = "FURTO", descricao: str = "Bicicleta levada da garagem.",
                     coordenadas: tuple[float, float] | None = (-9.6498, -35.7089), arquivos=None,
                     bairro: str | None = None):
    lat, lng = coordenadas if coordenadas else (None, None)
    return RegistroOcorrenciaService.registrar(
        morador,
        DadosOcorrencia(tipo=tipo, descricao=descricao, origem_local="MAPA", logradouro="Rua das Acácias",
                        numero="10", bairro=bairro or morador.bairro, latitude=lat, longitude=lng),
        arquivos=arquivos,
    )
