from django.test import TestCase
from django.urls import reverse

from core.tests.fabricas import criar_central, criar_morador, criar_ocorrencia
from notificacoes.exceptions import AlertaInvalido, NotificacaoNaoEncontrada
from notificacoes.models import Notificacao
from notificacoes.services import AlertaService, NotificacaoService
from ocorrencias.services import AnaliseService, StatusService

CENTRO = (-9.6498, -35.7089)


class AlertaTest(TestCase):
    """RF009, RNF008 e RS008."""

    def setUp(self):
        self.central = criar_central()
        self.autor = criar_morador("Carlos Menezes", coordenadas=CENTRO)
        self.vizinho = criar_morador("Vizinho Perto", coordenadas=(CENTRO[0] + 0.003, CENTRO[1]))   # ~330 m
        self.longe = criar_morador("Vizinho Longe", coordenadas=(CENTRO[0] + 0.006, CENTRO[1]))     # ~670 m
        self.outro_bairro = criar_morador("Outro Bairro", bairro="Ponta Verde", coordenadas=(-9.60, -35.70))
        self.ocorrencia = criar_ocorrencia(self.autor, coordenadas=CENTRO)
        AnaliseService.salvar(self.ocorrencia.codigo, responsavel=self.central, risco="ALTO")

    def test_alerta_vai_para_residencias_ate_500_metros(self):
        alerta = AlertaService.emitir(self.ocorrencia.codigo, mensagem="Roubo na Rua das Acácias. Evite o trecho.",
                                      responsavel=self.central)
        destinatarios = set(Notificacao.objects.filter(alerta=alerta).values_list("destinatario__nome", flat=True))
        self.assertEqual(destinatarios, {"Carlos Menezes", "Vizinho Perto"})
        self.assertEqual(alerta.criterio, "RAIO")
        self.assertEqual(alerta.risco, "ALTO")

    def test_sem_coordenadas_vai_para_o_bairro(self):
        ocorrencia = criar_ocorrencia(self.autor, coordenadas=None)
        AnaliseService.salvar(ocorrencia.codigo, responsavel=self.central, risco="MEDIO")
        alerta = AlertaService.emitir(ocorrencia.codigo, mensagem="Atenção na Rua das Acácias.", responsavel=self.central)
        self.assertEqual(alerta.criterio, "BAIRRO")
        self.assertEqual(alerta.total_destinatarios, 3)

    def test_mensagem_nao_pode_identificar_o_autor(self):
        with self.assertRaisesMessage(AlertaInvalido, "nome"):
            AlertaService.emitir(self.ocorrencia.codigo, mensagem="Carlos Menezes foi roubado.", responsavel=self.central)
        with self.assertRaisesMessage(AlertaInvalido, "número"):
            AlertaService.emitir(self.ocorrencia.codigo, mensagem="Roubo na Rua das Acácias, 10.",
                                 responsavel=self.central)
        with self.assertRaisesMessage(AlertaInvalido, "280"):
            AlertaService.emitir(self.ocorrencia.codigo, mensagem="x" * 281, responsavel=self.central)

    def test_alerta_exige_ocorrencia_classificada(self):
        sem_analise = criar_ocorrencia(self.autor)
        with self.assertRaises(AlertaInvalido):
            AlertaService.emitir(sem_analise.codigo, mensagem="Atenção.", responsavel=self.central)

    def test_tela_de_alerta_mostra_previa_de_destinatarios(self):
        self.client.force_login(self.central)
        resposta = self.client.get(reverse("notificacoes:alertas"), {"ocorrencia": self.ocorrencia.codigo})
        self.assertContains(resposta, "2 moradores")


class CentralDeNotificacoesTest(TestCase):
    def setUp(self):
        self.central = criar_central()
        self.morador = criar_morador()
        self.ocorrencia = criar_ocorrencia(self.morador)
        StatusService().atualizar(self.ocorrencia.codigo, responsavel=self.central, novo_status="EM_ANALISE")

    def test_nao_lidas_e_marcar_como_lida(self):
        self.assertEqual(NotificacaoService.contar_nao_lidas(self.morador), 1)
        notificacao = Notificacao.objects.get()
        self.client.force_login(self.morador)
        resposta = self.client.post(reverse("notificacoes:marcar_lida", args=[notificacao.codigo]), {"abrir": "1"})
        self.assertRedirects(resposta, reverse("ocorrencias:detalhe", args=[self.ocorrencia.codigo]))
        self.assertEqual(NotificacaoService.contar_nao_lidas(self.morador), 0)

    def test_nao_marca_notificacao_de_outra_pessoa(self):
        outro = criar_morador()
        with self.assertRaises(NotificacaoNaoEncontrada):
            NotificacaoService.marcar_como_lida(Notificacao.objects.get().codigo, outro)

    def test_tela_de_notificacoes(self):
        self.client.force_login(self.morador)
        resposta = self.client.get(reverse("notificacoes:lista"), {"filtro": "nao_lidas"})
        self.assertContains(resposta, self.ocorrencia.protocolo)
        self.assertContains(resposta, "Não lidas (1)")
