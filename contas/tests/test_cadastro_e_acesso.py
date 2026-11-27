from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from auditoria.models import Evento, RegistroAuditoria
from contas.exceptions import DadoInvalido, DadoJaCadastrado, MuitasTentativas
from contas.models import HistoricoConta, Usuario
from contas.services import CadastroService, DadosMorador, Endereco
from core.tests.fabricas import SENHA, criar_central, criar_morador, gerar_cpf, imagem


def dados(**alteracoes):
    base = dict(nome="Mariana Souza", cpf=gerar_cpf(), email="nova@teste.com", telefone="82988881234",
                data_nascimento=date(1990, 1, 1), sexo="FEMININO", senha="senha1234",
                endereco=Endereco("57000000", "Rua A", "1", "", "Centro", "Maceió", "AL"))
    base.update(alteracoes)
    return DadosMorador(**base)


class CadastroServiceTest(TestCase):
    """RF001."""

    def test_cadastro_cria_morador_com_senha_protegida_e_historico(self):
        usuario = CadastroService.cadastrar_morador(dados(), foto=imagem())
        self.assertEqual(usuario.perfil, "MORADOR")
        self.assertNotEqual(usuario.password, "senha1234")
        self.assertTrue(usuario.check_password("senha1234"))
        self.assertTrue(usuario.foto.name.startswith("fotos/"))
        self.assertTrue(HistoricoConta.objects.filter(usuario=usuario, operacao="CADASTRO").exists())

    def test_cpf_duplicado(self):
        morador = criar_morador()
        with self.assertRaises(DadoJaCadastrado) as erro:
            CadastroService.cadastrar_morador(dados(cpf=morador.cpf), foto=imagem())
        self.assertEqual(erro.exception.campo, "cpf")

    def test_email_duplicado_sem_diferenciar_maiusculas(self):
        criar_morador(email="igual@teste.com")
        with self.assertRaises(DadoJaCadastrado):
            CadastroService.cadastrar_morador(dados(email="IGUAL@teste.com"), foto=imagem())

    def test_menor_de_18_anos(self):
        hoje = timezone.localdate()
        nascimento = hoje.replace(year=hoje.year - 17)
        with self.assertRaises(DadoInvalido) as erro:
            CadastroService.cadastrar_morador(dados(data_nascimento=nascimento), foto=imagem())
        self.assertEqual(erro.exception.campo, "data_nascimento")

    def test_senha_sem_numeros(self):
        with self.assertRaises(DadoInvalido):
            CadastroService.cadastrar_morador(dados(senha="somenteletras"), foto=imagem())

    def test_bloqueia_apos_cinco_duplicidades_da_mesma_origem(self):
        """RS002."""
        existente = criar_morador()
        for _ in range(5):
            with self.assertRaises(DadoJaCadastrado):
                CadastroService.cadastrar_morador(dados(cpf=existente.cpf), foto=imagem(), origem="10.0.0.1")
        with self.assertRaises(MuitasTentativas):
            CadastroService.cadastrar_morador(dados(), foto=imagem(), origem="10.0.0.1")
        self.assertTrue(RegistroAuditoria.objects.filter(evento=Evento.CADASTRO_BLOQUEADO).exists())


class CadastroViewTest(TestCase):
    def test_formulario_mostra_erros_dos_campos(self):
        resposta = self.client.post(reverse("contas:cadastro"), {"nome": "X", "cpf": "123"})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "CPF inválido.")
        self.assertFalse(Usuario.objects.exists())

    def test_cadastro_completo_entra_no_sistema(self):
        resposta = self.client.post(reverse("contas:cadastro"), {
            "nome": "Mariana Souza", "cpf": "529.982.247-25", "cep": "57000-000", "logradouro": "Rua A",
            "numero": "1", "bairro": "Centro", "cidade": "Maceió", "uf": "al", "telefone": "(82) 98888-1234",
            "email": "m@teste.com", "data_nascimento": "10/03/1990", "sexo": "FEMININO", "foto": imagem(),
            "senha": "senha1234", "confirmar_senha": "senha1234", "aceite": "on",
        })
        self.assertRedirects(resposta, reverse("ocorrencias:inicio"))
        self.assertEqual(Usuario.objects.get().uf, "AL")

    def test_senhas_diferentes(self):
        resposta = self.client.post(reverse("contas:cadastro"), {"senha": "senha1234", "confirmar_senha": "outra123"})
        self.assertContains(resposta, "As senhas não coincidem.")


class AcessoTest(TestCase):
    """RF002, RS001 e RS004."""

    @classmethod
    def setUpTestData(cls):
        cls.morador = criar_morador(email="mariana@teste.com")
        cls.central = criar_central()

    def entrar(self, identificador, senha=SENHA, url="contas:entrar", **extra):
        return self.client.post(reverse(url), {"identificador": identificador, "senha": senha, **extra})

    def test_morador_entra_pelo_email_e_vai_ao_inicio(self):
        self.assertRedirects(self.entrar("mariana@teste.com"), reverse("ocorrencias:inicio"))

    def test_entra_pelo_cpf_com_mascara(self):
        cpf = self.morador.cpf
        formatado = f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
        self.assertRedirects(self.entrar(formatado), reverse("ocorrencias:inicio"))

    def test_central_vai_para_lista_de_ocorrencias(self):
        self.assertRedirects(self.entrar(self.central.email, url="contas:entrar_central"),
                             reverse("ocorrencias:central_lista"))

    def test_senha_errada_mostra_mensagem_generica(self):
        resposta = self.entrar("mariana@teste.com", "errada123")
        self.assertContains(resposta, "CPF/e-mail ou senha inválidos.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_conta_inexistente_tem_a_mesma_mensagem(self):
        self.assertContains(self.entrar("ninguem@teste.com"), "CPF/e-mail ou senha inválidos.")

    def test_conta_inativa_nao_entra(self):
        Usuario.objects.filter(pk=self.morador.pk).update(is_active=False)
        self.assertContains(self.entrar("mariana@teste.com"), "CPF/e-mail ou senha inválidos.")

    def test_cinco_falhas_bloqueiam_ate_a_senha_certa(self):
        for _ in range(5):
            self.entrar("mariana@teste.com", "errada123")
        resposta = self.entrar("mariana@teste.com")
        self.assertContains(resposta, "Muitas tentativas. Tente novamente mais tarde.")
        self.assertTrue(RegistroAuditoria.objects.filter(evento=Evento.LOGIN_BLOQUEADO).exists())

    def test_next_externo_e_ignorado(self):
        resposta = self.entrar("mariana@teste.com", next="https://exemplo.com/")
        self.assertRedirects(resposta, reverse("ocorrencias:inicio"))

    def test_next_interno_e_respeitado(self):
        resposta = self.entrar("mariana@teste.com", next=reverse("ocorrencias:minhas"))
        self.assertRedirects(resposta, reverse("ocorrencias:minhas"))

    def test_sair_somente_por_post(self):
        self.client.force_login(self.morador)
        self.assertEqual(self.client.get(reverse("contas:sair")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("contas:sair")), reverse("contas:entrar"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_sessao_expira_em_30_minutos(self):
        from django.conf import settings

        self.assertEqual(settings.SESSION_COOKIE_AGE, 1800)
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)

    def test_conta_inativada_perde_a_sessao(self):
        self.client.force_login(self.morador)
        Usuario.objects.filter(pk=self.morador.pk).update(is_active=False)
        resposta = self.client.get(reverse("ocorrencias:inicio"))
        self.assertEqual(resposta.status_code, 302)
        self.assertIn(reverse("contas:entrar"), resposta.url)

    def test_morador_nao_abre_area_da_central(self):
        self.client.force_login(self.morador)
        self.assertEqual(self.client.get(reverse("ocorrencias:central_lista")).status_code, 403)
        self.assertTrue(RegistroAuditoria.objects.filter(evento=Evento.ACESSO_NEGADO).exists())
