from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.tests.fabricas import criar_central, criar_morador, criar_ocorrencia, imagem
from ocorrencias.models import Analise, Ocorrencia, RegistroHistorico
from ocorrencias.services import AnaliseService, DenunciaService, RetencaoService


class MapaTest(TestCase):
    """RF014 e RS009."""

    def setUp(self):
        self.morador = criar_morador()
        self.central = criar_central()
        criar_ocorrencia(self.morador, coordenadas=(-9.651234, -35.712345))
        criar_ocorrencia(self.morador, coordenadas=None, bairro="Centro")

    def test_morador_recebe_so_celulas_sem_coordenadas_exatas(self):
        self.client.force_login(self.morador)
        dados = self.client.get(reverse("ocorrencias:mapa_dados")).json()
        self.assertEqual(list(dados), ["calor"])
        self.assertEqual(dados["calor"][0]["quantidade"], 1)
        self.assertNotIn("-9.651234", str(dados))

    def test_central_recebe_marcadores(self):
        self.client.force_login(self.central)
        dados = self.client.get(reverse("ocorrencias:central_mapa_dados")).json()
        self.assertEqual(dados["total"], 1)
        self.assertEqual(dados["marcadores"][0]["lat"], -9.651234)

    def test_morador_nao_acessa_dados_da_central(self):
        self.client.force_login(self.morador)
        self.assertEqual(self.client.get(reverse("ocorrencias:central_mapa_dados")).status_code, 403)


class RetencaoTest(TestCase):
    """RNF007: após 3 meses ficam só protocolo, data, morador, local e tipo."""

    def setUp(self):
        self.morador = criar_morador()
        self.central = criar_central()
        antiga = timezone.now() - timedelta(days=120)
        self.antiga = Ocorrencia.objects.create(
            morador=self.morador, tipo="FURTO", descricao="Detalhe antigo", origem_local="MAPA",
            logradouro="Rua A", bairro="Centro", registrada_em=antiga, status_atualizado_em=antiga,
        )
        RegistroHistorico.objects.create(ocorrencia=self.antiga, tipo="REGISTRO", valor_novo="REGISTRADA")
        AnaliseService.salvar(self.antiga.codigo, responsavel=self.central, risco="ALTO")
        DenunciaService.salvar(self.antiga.codigo, responsavel=self.central, motivo="Suspeita", situacao="EM_ANALISE")
        self.recente = criar_ocorrencia(self.morador, arquivos=[imagem()])

    def test_resume_somente_as_antigas(self):
        resultado = RetencaoService().aplicar()
        self.assertEqual(resultado.ocorrencias_resumidas, 1)
        self.antiga.refresh_from_db()
        self.assertIsNone(self.antiga.descricao)
        self.assertIsNotNone(self.antiga.dados_eliminados_em)
        self.assertEqual((self.antiga.protocolo, self.antiga.tipo, self.antiga.logradouro),
                         (self.antiga.protocolo, "FURTO", "Rua A"))
        self.assertFalse(Analise.objects.filter(ocorrencia=self.antiga).exists())
        # O histórico da denúncia segue o prazo de 5 anos (RF013).
        self.assertEqual(set(self.antiga.historico.values_list("tipo", flat=True)), {"DENUNCIA"})
        self.recente.refresh_from_db()
        self.assertEqual(self.recente.evidencias.count(), 1)
