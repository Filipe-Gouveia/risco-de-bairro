"""Regras protegidas no próprio banco pelos gatilhos de banco/02_gatilhos.sql."""

from django.db import IntegrityError, connection, transaction
from django.db.utils import DatabaseError
from django.test import TestCase

from contas.models import Usuario
from core.tests.fabricas import criar_central, criar_morador, criar_ocorrencia
from ocorrencias.models import Evidencia, Ocorrencia, RegistroHistorico, ResumoHistorico


class GatilhosTest(TestCase):
    def setUp(self):
        self.morador = criar_morador()
        self.ocorrencia = criar_ocorrencia(self.morador)

    def assertBancoRecusa(self, funcao):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                funcao()

    def test_historico_nao_pode_ser_alterado_nem_excluido(self):
        registro = RegistroHistorico.objects.get(ocorrencia=self.ocorrencia)
        self.assertBancoRecusa(lambda: RegistroHistorico.objects.filter(pk=registro.pk).update(valor_novo="X"))
        self.assertBancoRecusa(lambda: RegistroHistorico.objects.filter(pk=registro.pk).delete())

    def test_dados_enviados_pelo_morador_nao_mudam(self):
        self.assertBancoRecusa(lambda: Ocorrencia.objects.filter(pk=self.ocorrencia.pk).update(tipo="ROUBO"))
        self.assertBancoRecusa(lambda: Ocorrencia.objects.filter(pk=self.ocorrencia.pk).update(descricao="Outra"))

    def test_encerrar_sem_analise_e_recusado_pelo_banco(self):
        self.assertBancoRecusa(lambda: Ocorrencia.objects.filter(pk=self.ocorrencia.pk).update(status="ENCERRADA"))

    def test_conta_nao_e_excluida(self):
        self.assertBancoRecusa(lambda: Usuario.objects.filter(pk=self.morador.pk).delete())

    def test_perfil_nao_muda(self):
        self.assertBancoRecusa(lambda: Usuario.objects.filter(pk=self.morador.pk).update(perfil="CENTRAL"))

    def test_ultima_central_ativa(self):
        central = criar_central()
        self.assertBancoRecusa(lambda: Usuario.objects.filter(pk=central.pk).update(is_active=False))

    def test_sexta_evidencia_e_recusada(self):
        for i in range(5):
            Evidencia.objects.create(ocorrencia=self.ocorrencia, arquivo=f"evidencias/{i}.png", categoria="IMAGEM",
                                     nome_original=f"{i}.png", tamanho_bytes=10)
        self.assertBancoRecusa(lambda: Evidencia.objects.create(
            ocorrencia=self.ocorrencia, arquivo="evidencias/6.png", categoria="IMAGEM", nome_original="6.png",
            tamanho_bytes=10))

    def test_check_de_tamanho_por_categoria(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Evidencia.objects.create(ocorrencia=self.ocorrencia, arquivo="evidencias/x.png", categoria="IMAGEM",
                                     nome_original="x.png", tamanho_bytes=20 * 1024 * 1024)

    def test_visao_do_historico(self):
        linha = ResumoHistorico.objects.get(pk=self.ocorrencia.pk)
        self.assertEqual(linha.protocolo, self.ocorrencia.protocolo)
        self.assertEqual(linha.morador_nome, self.morador.nome)
        self.assertEqual(linha.status, "REGISTRADA")
        self.assertEqual(linha.ultima_alteracao_por, "Sistema")

    def test_indices_e_visoes_existem(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT indexname FROM pg_indexes WHERE indexname = 'ix_ocorrencia_status_registro'")
            self.assertEqual(cursor.fetchone()[0], "ix_ocorrencia_status_registro")
            cursor.execute("SELECT count(*) FROM pg_views WHERE viewname LIKE 'vw_%'")
            self.assertEqual(cursor.fetchone()[0], 2)

