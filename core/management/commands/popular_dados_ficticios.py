"""Cria dados fictícios para demonstração e testes manuais (RS011 ³).

Nenhum dado real de morador deve ser usado fora do ambiente de produção.
Todos os registros passam pelos services, ou seja, pelas mesmas regras da interface.
"""

import io
import random
from datetime import date

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageDraw

from contas.models import Usuario
from contas.services import CadastroService, DadosMorador, Endereco, UsuarioService
from notificacoes.services import AlertaService
from ocorrencias.services import AnaliseService, DadosOcorrencia, DenunciaService, RegistroOcorrenciaService, StatusService

SENHA_PADRAO = "senha1234"


def gerar_cpf(semente: int) -> str:
    aleatorio = random.Random(semente)
    base = [aleatorio.randint(0, 9) for _ in range(9)]
    for _ in range(2):
        soma = sum(d * p for d, p in zip(base, range(len(base) + 1, 1, -1), strict=True))
        resto = (soma * 10) % 11
        base.append(0 if resto == 10 else resto)
    return "".join(map(str, base))


def foto(cor: str, nome: str) -> SimpleUploadedFile:
    imagem = Image.new("RGB", (240, 240), cor)
    ImageDraw.Draw(imagem).ellipse((70, 40, 170, 140), fill="white")
    saida = io.BytesIO()
    imagem.save(saida, "PNG")
    return SimpleUploadedFile(f"{nome}.png", saida.getvalue(), content_type="image/png")


MORADORES = [
    ("Mariana Souza", "mariana.souza@email.com", "Rua das Acácias", "120", (0.0004, -0.0006), "#2563EB"),
    ("Carlos Menezes", "carlos.menezes@email.com", "Avenida Central", "455", (-0.0012, 0.0010), "#059669"),
    ("Ana Paula Lima", "ana.lima@email.com", "Rua dos Ipês", "88", (0.0021, 0.0017), "#D97706"),
    ("João Pedro Alves", "joao.alves@email.com", "Rua das Palmeiras", "33", (-0.0025, -0.0019), "#7C3AED"),
    ("Beatriz Rocha", "beatriz.rocha@email.com", "Rua dos Ipês", "12", (0.0018, 0.0022), "#DB2777"),
]

OCORRENCIAS = [
    (0, "FURTO", "Bicicleta azul levada da garagem durante a madrugada. O portão estava fechado e a corrente foi cortada.", "EM_ATENDIMENTO", "MEDIO"),
    (0, "SITUACAO_SUSPEITA", "Carro prata parado há cerca de uma hora em frente à praça, com duas pessoas observando as casas da rua.", "REGISTRADA", None),
    (2, "ACIDENTE", "Colisão entre moto e carro no cruzamento. Uma pessoa com ferimentos leves; o SAMU já foi chamado.", "EM_ATENDIMENTO", "ALTO"),
    (3, "ROUBO", "Pedestre abordado por duas pessoas de moto, que levaram o celular. Ninguém ficou ferido.", "EM_ATENDIMENTO", "ALTO"),
    (4, "INCENDIO", "Fumaça saindo de terreno baldio ao lado das casas. O Corpo de Bombeiros já foi acionado.", "ENCERRADA", "MEDIO"),
    (1, "OUTROS", "Poste com lâmpada queimada deixando a rua escura no trecho perto da escola.", "ENCERRADA", "BAIXO"),
    (2, "SITUACAO_SUSPEITA", "Pessoa tentando abrir portões de garagem durante a noite.", "EM_ANALISE", "MEDIO"),
]


class Command(BaseCommand):
    help = "Cria usuários e ocorrências fictícios para demonstração."

    def handle(self, *args, **opcoes):
        if Usuario.objects.exists():
            raise CommandError("O banco já tem usuários. Use um banco vazio para os dados fictícios.")
        centro_lat, centro_lng = settings.MAPA_CENTRO
        central, _ = UsuarioService.criar_central(
            nome="Rodrigo Silva", cpf=gerar_cpf(1), email="rodrigo.silva@central.com", telefone="82988880000",
            responsavel=None,
        )
        central.set_password(SENHA_PADRAO)
        central.deve_trocar_senha = False
        central.save()
        UsuarioService.criar_central(nome="Patrícia Gomes", cpf=gerar_cpf(2), email="patricia.gomes@central.com",
                                     telefone="82988881111", responsavel=central)

        moradores = []
        for i, (nome, email, rua, numero, (dlat, dlng), cor) in enumerate(MORADORES):
            morador = CadastroService.cadastrar_morador(
                DadosMorador(
                    nome=nome, cpf=gerar_cpf(10 + i), email=email, telefone=f"829{88881234 + i:08d}",
                    data_nascimento=date(1985 + i, 3, 10), sexo=["FEMININO", "MASCULINO"][i % 2], senha=SENHA_PADRAO,
                    endereco=Endereco(cep="57000000", logradouro=rua, numero=numero, complemento="", bairro="Jardim das Palmeiras",
                                      cidade="Maceió", uf="AL"),
                ),
                foto=foto(cor, nome.split()[0].lower()),
                origem="dados-ficticios",
            )
            morador.residencia_latitude = round(centro_lat + dlat, 6)
            morador.residencia_longitude = round(centro_lng + dlng, 6)
            morador.save(update_fields=["residencia_latitude", "residencia_longitude"])
            moradores.append(morador)

        ordem = ["REGISTRADA", "EM_ANALISE", "EM_ATENDIMENTO", "ENCERRADA"]
        aleatorio = random.Random(7)
        for indice, tipo, descricao, status, risco in OCORRENCIAS:
            morador = moradores[indice]
            ocorrencia = RegistroOcorrenciaService.registrar(
                morador,
                DadosOcorrencia(
                    tipo=tipo, descricao=descricao, origem_local="MAPA", logradouro=morador.logradouro,
                    numero=morador.numero, bairro=morador.bairro,
                    latitude=float(morador.residencia_latitude) + aleatorio.uniform(-0.0008, 0.0008),
                    longitude=float(morador.residencia_longitude) + aleatorio.uniform(-0.0008, 0.0008),
                ),
            )
            if risco:
                StatusService().atualizar(ocorrencia.codigo, responsavel=central, novo_status="EM_ANALISE",
                                          observacao="A Central está verificando as informações do registro.")
                AnaliseService.salvar(ocorrencia.codigo, responsavel=central, risco=risco,
                                      observacoes="Contato com o morador confirmou o relato.")
            for proximo in ordem[2: ordem.index(status) + 1]:
                StatusService().atualizar(ocorrencia.codigo, responsavel=central, novo_status=proximo,
                                          observacao="Vigilante enviado ao local para orientar os moradores."
                                          if proximo == "EM_ATENDIMENTO" else "Atendimento concluído.")
            if tipo == "SITUACAO_SUSPEITA" and status == "EM_ANALISE":
                DenunciaService.salvar(ocorrencia.codigo, responsavel=central, situacao="EM_ANALISE",
                                       motivo="Vigilante foi ao endereço e não encontrou sinais da situação relatada.")

            if tipo == "ROUBO":
                AlertaService.emitir(ocorrencia.codigo, responsavel=central, mensagem=(
                    "Roubo a pedestre registrado na Rua das Palmeiras. Evite circular sozinho no trecho à noite "
                    "e acione a Central se notar algo suspeito."))

        self.stdout.write(self.style.SUCCESS("Dados fictícios criados."))
        self.stdout.write(f"Central: rodrigo.silva@central.com / {SENHA_PADRAO}")
        self.stdout.write(f"Morador: mariana.souza@email.com / {SENHA_PADRAO}")
