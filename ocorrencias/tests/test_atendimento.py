from django.test import TestCase
from django.urls import reverse

from core.tests.fabricas import criar_central, criar_morador, criar_ocorrencia
from notificacoes.models import Notificacao
from ocorrencias.dominio.status import FluxoDeStatus, TransicaoInvalida
from ocorrencias.exceptions import AnaliseNaoPermitida, DadosDaOcorrenciaInvalidos, DenunciaInvalida
from ocorrencias.models import RegistroHistorico
from ocorrencias.services import AnaliseService, DenunciaService, StatusService


class FluxoDeStatusTest(TestCase):
    def test_regras_do_rf010(self):
        fluxo = FluxoDeStatus()
        with self.assertRaises(TransicaoInvalida):
            fluxo.validar("EM_ANALISE", "EM_ANALISE", justificativa="", analise_concluida=True)
        with self.assertRaises(TransicaoInvalida):
            fluxo.validar("EM_ATENDIMENTO", "ENCERRADA", justificativa="", analise_concluida=False)
        with self.assertRaises(TransicaoInvalida):
            fluxo.validar("EM_ATENDIMENTO", "REGISTRADA", justificativa=" ", analise_concluida=True)
        transicao = fluxo.validar("EM_ATENDIMENTO", "REGISTRADA", justificativa="Registro duplicado", analise_concluida=True)
        self.assertTrue(transicao.eh_retorno)


class AtendimentoTest(TestCase):
    """RF008, RF010 e RF013."""

    def setUp(self):
        self.morador = criar_morador()
        self.central = criar_central()
        self.ocorrencia = criar_ocorrencia(self.morador)

    def test_status_notifica_o_morador_e_guarda_historico(self):
        StatusService().atualizar(self.ocorrencia.codigo, responsavel=self.central, novo_status="EM_ANALISE",
                                  observacao="Verificando")
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, "EM_ANALISE")
        notificacao = Notificacao.objects.get(destinatario=self.morador)
        self.assertIn(self.ocorrencia.protocolo, notificacao.mensagem)
        registro = RegistroHistorico.objects.get(ocorrencia=self.ocorrencia, tipo="STATUS")
        self.assertEqual((registro.valor_anterior, registro.valor_novo), ("REGISTRADA", "EM_ANALISE"))
        self.assertEqual(registro.responsavel, self.central)

    def test_encerrar_sem_analise_e_bloqueado(self):
        with self.assertRaises(TransicaoInvalida):
            StatusService().atualizar(self.ocorrencia.codigo, responsavel=self.central, novo_status="ENCERRADA")

    def test_observacao_acima_de_500_caracteres(self):
        with self.assertRaises(DadosDaOcorrenciaInvalidos):
            StatusService().atualizar(self.ocorrencia.codigo, responsavel=self.central, novo_status="EM_ANALISE",
                                      observacao="x" * 501)

    def test_analise_obrigatoria_e_historico_com_valor_anterior(self):
        AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="MEDIO", observacoes="Contato 19h")
        AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="ALTO", observacoes="Contato 19h")
        mudanca = RegistroHistorico.objects.filter(ocorrencia=self.ocorrencia, campo="risco").first()
        self.assertEqual((mudanca.valor_anterior, mudanca.valor_novo), ("MEDIO", "ALTO"))
        with self.assertRaises(DadosDaOcorrenciaInvalidos):
            AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="")

    def test_analise_nao_muda_depois_de_encerrada(self):
        AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="BAIXO")
        StatusService().atualizar(self.ocorrencia.codigo, responsavel=self.central, novo_status="ENCERRADA")
        with self.assertRaises(AnaliseNaoPermitida):
            AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="ALTO")

    def test_morador_nao_ve_observacoes_internas(self):
        AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="MEDIO",
                              observacoes="NOTA INTERNA SIGILOSA")
        StatusService().atualizar(self.ocorrencia.codigo, responsavel=self.central, novo_status="EM_ANALISE",
                                  observacao="Equipe a caminho")
        self.client.force_login(self.morador)
        resposta = self.client.get(reverse("ocorrencias:detalhe", args=[self.ocorrencia.codigo]))
        self.assertContains(resposta, "Equipe a caminho")
        self.assertNotContains(resposta, "NOTA INTERNA SIGILOSA")

    def test_denuncia_exige_motivo_e_justificativa_para_concluir(self):
        with self.assertRaises(DenunciaInvalida):
            DenunciaService.salvar(self.ocorrencia.codigo, responsavel=self.central, motivo="", situacao="EM_ANALISE")
        DenunciaService.salvar(self.ocorrencia.codigo, responsavel=self.central, motivo="Sem retorno",
                               situacao="EM_ANALISE")
        with self.assertRaises(DenunciaInvalida):
            DenunciaService.salvar(self.ocorrencia.codigo, responsavel=self.central, motivo="", situacao="CONFIRMADA")
        denuncia = DenunciaService.salvar(self.ocorrencia.codigo, responsavel=self.central, motivo="",
                                          situacao="CONFIRMADA", justificativa="Sem resposta em 12 horas.")
        self.assertIsNotNone(denuncia.concluida_em)
        with self.assertRaisesMessage(DenunciaInvalida, "concluída"):
            DenunciaService.salvar(self.ocorrencia.codigo, responsavel=self.central, motivo="",
                                   situacao="EM_ANALISE")

    def test_denuncia_nao_bloqueia_a_conta_do_morador(self):
        DenunciaService.salvar(self.ocorrencia.codigo, responsavel=self.central, motivo="Sem retorno",
                               situacao="CONFIRMADA", justificativa="Sem resposta.")
        self.morador.refresh_from_db()
        self.assertTrue(self.morador.is_active)

    def test_tela_de_status_por_post(self):
        self.client.force_login(self.central)
        url = reverse("ocorrencias:status", args=[self.ocorrencia.codigo])
        resposta = self.client.post(url, {"novo_status": "EM_ANALISE", "observacao": ""})
        self.assertRedirects(resposta, reverse("ocorrencias:central_detalhe", args=[self.ocorrencia.codigo]))
        resposta = self.client.post(url, {"novo_status": "REGISTRADA"})
        self.assertContains(resposta, "justificativa")
