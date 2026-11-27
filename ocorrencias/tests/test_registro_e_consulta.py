import re

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from auditoria.models import Evento, RegistroAuditoria
from core.exceptions import ArquivoInvalido
from core.tests.fabricas import criar_central, criar_morador, criar_ocorrencia, imagem
from ocorrencias.exceptions import DadosDaOcorrenciaInvalidos, OcorrenciaNaoEncontrada
from ocorrencias.models import RegistroHistorico
from ocorrencias.services import ConsultaOcorrenciaService, DadosOcorrencia, RegistroOcorrenciaService


class RegistroTest(TestCase):
    """RF004."""

    def setUp(self):
        self.morador = criar_morador(coordenadas=(-9.6498, -35.7089))

    def test_protocolo_sequencial_e_status_inicial(self):
        primeira = criar_ocorrencia(self.morador)
        segunda = criar_ocorrencia(self.morador)
        self.assertRegex(primeira.protocolo, r"^OC-\d{4}-\d{6}$")
        numero = lambda o: int(re.search(r"(\d{6})$", o.protocolo).group(1))  # noqa: E731
        self.assertEqual(numero(segunda), numero(primeira) + 1)
        self.assertEqual(primeira.status, "REGISTRADA")
        registro = RegistroHistorico.objects.get(ocorrencia=primeira)
        self.assertIsNone(registro.responsavel)

    def test_residencia_usa_endereco_do_cadastro_e_nao_do_formulario(self):
        ocorrencia = RegistroOcorrenciaService.registrar(self.morador, DadosOcorrencia(
            tipo="ROUBO", descricao="Teste", origem_local="RESIDENCIA", logradouro="Rua Inventada", bairro="Outro"))
        self.assertEqual(ocorrencia.logradouro, self.morador.logradouro)
        self.assertEqual(float(ocorrencia.latitude), -9.6498)

    def test_outro_local_exige_ponto_de_referencia(self):
        with self.assertRaises(DadosDaOcorrenciaInvalidos) as erro:
            RegistroOcorrenciaService.registrar(self.morador, DadosOcorrencia(
                tipo="ROUBO", descricao="Teste", origem_local="OUTRO", logradouro="Rua B", bairro="Centro"))
        self.assertEqual(erro.exception.campo, "ponto_referencia")

    def test_sem_mapa_registra_so_com_texto(self):
        ocorrencia = RegistroOcorrenciaService.registrar(self.morador, DadosOcorrencia(
            tipo="OUTROS", descricao="Poste apagado", origem_local="OUTRO", logradouro="Rua B", bairro="Centro",
            ponto_referencia="Perto da escola"))
        self.assertIsNone(ocorrencia.latitude)

    def test_descricao_so_com_espacos(self):
        with self.assertRaises(DadosDaOcorrenciaInvalidos):
            criar_ocorrencia(self.morador, descricao="    ")

    def test_mais_de_cinco_evidencias(self):
        with self.assertRaises(DadosDaOcorrenciaInvalidos):
            criar_ocorrencia(self.morador, arquivos=[imagem(f"{i}.png") for i in range(6)])

    def test_evidencia_invalida_nao_deixa_registro_parcial(self):
        with self.assertRaises(ArquivoInvalido):
            criar_ocorrencia(self.morador, arquivos=[imagem(), SimpleUploadedFile("x.pdf", b"nao e pdf")])
        self.assertFalse(self.morador.ocorrencias.exists())

    def test_tela_de_registro_mostra_protocolo(self):
        self.client.force_login(self.morador)
        resposta = self.client.post(reverse("ocorrencias:registrar"), {
            "tipo": "FURTO", "origem_local": "RESIDENCIA", "descricao": "Bicicleta levada", "evidencias": [imagem()],
        }, follow=True)
        ocorrencia = self.morador.ocorrencias.get()
        self.assertContains(resposta, ocorrencia.protocolo)
        self.assertEqual(ocorrencia.evidencias.count(), 1)

    def test_aviso_de_emergencia_antes_do_envio(self):
        self.client.force_login(self.morador)
        resposta = self.client.get(reverse("ocorrencias:registrar"))
        self.assertContains(resposta, "Polícia Militar (190), o SAMU (192) ou o Corpo de Bombeiros (193)")


class ConsultaTest(TestCase):
    """RF005, RF006, RF007 e RS005."""

    def setUp(self):
        self.dono = criar_morador()
        self.outro = criar_morador()
        self.central = criar_central()
        self.ocorrencia = criar_ocorrencia(self.dono, descricao="Texto <script>alert(1)</script>",
                                           arquivos=[imagem()])

    def test_morador_ve_somente_as_suas(self):
        pagina = ConsultaOcorrenciaService.listar_do_morador(self.outro)
        self.assertEqual(len(pagina), 0)

    def test_outro_morador_recebe_404_e_tentativa_e_auditada(self):
        self.client.force_login(self.outro)
        resposta = self.client.get(reverse("ocorrencias:detalhe", args=[self.ocorrencia.codigo]))
        self.assertEqual(resposta.status_code, 404)
        self.assertNotContains(resposta, self.ocorrencia.protocolo, status_code=404)
        self.assertTrue(RegistroAuditoria.objects.filter(evento=Evento.ACESSO_NEGADO, usuario=self.outro).exists())

    def test_evidencia_de_outro_morador_e_negada(self):
        evidencia = self.ocorrencia.evidencias.get()
        url = reverse("ocorrencias:evidencia", args=[self.ocorrencia.codigo, evidencia.codigo])
        self.client.force_login(self.outro)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.dono)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_texto_com_script_aparece_escapado(self):
        self.client.force_login(self.central)
        resposta = self.client.get(reverse("ocorrencias:central_detalhe", args=[self.ocorrencia.codigo]))
        self.assertContains(resposta, "&lt;script&gt;")
        self.assertNotContains(resposta, "<script>alert(1)</script>")

    def test_central_ve_dados_do_morador(self):
        self.client.force_login(self.central)
        resposta = self.client.get(reverse("ocorrencias:central_detalhe", args=[self.ocorrencia.codigo]))
        self.assertContains(resposta, self.dono.nome)
        self.assertContains(resposta, "Morador que registrou")

    def test_filtros_combinados_da_central(self):
        criar_ocorrencia(self.outro, tipo="ROUBO")
        self.client.force_login(self.central)
        resposta = self.client.get(reverse("ocorrencias:central_lista"), {"tipo": "ROUBO", "risco": "NAO_CLASSIFICADA"})
        self.assertEqual(resposta.context["pagina"].paginator.count, 1)

    def test_pesquisa_por_protocolo_do_morador(self):
        self.client.force_login(self.dono)
        resposta = self.client.get(reverse("ocorrencias:minhas"), {"protocolo": "nao-existe"})
        self.assertContains(resposta, "Nenhuma ocorrência encontrada.")

    def test_obter_do_morador_levanta_excecao_de_dominio(self):
        with self.assertRaises(OcorrenciaNaoEncontrada):
            ConsultaOcorrenciaService.obter_do_morador(self.ocorrencia.codigo, self.outro)

    def test_lista_da_central_sem_consultas_extras(self):
        for _ in range(3):
            criar_ocorrencia(self.dono)
        with self.assertNumQueries(2):
            list(ConsultaOcorrenciaService.listar_para_central())
