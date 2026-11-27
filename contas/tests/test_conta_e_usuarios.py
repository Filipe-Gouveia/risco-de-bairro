from django.test import TestCase
from django.urls import reverse

from auditoria.models import Evento, RegistroAuditoria
from contas.exceptions import DadoJaCadastrado, OperacaoNaoPermitida, SenhaAtualIncorreta
from contas.models import HistoricoConta, Perfil, Usuario
from contas.services import ContaService, DadosConta, DadosIdentificacao, Endereco, UsuarioService
from core.tests.fabricas import SENHA, criar_central, criar_morador


def dados_conta(usuario, **alteracoes):
    base = dict(nome=usuario.nome, email=usuario.email, telefone=usuario.telefone,
                endereco=Endereco(usuario.cep, usuario.logradouro, usuario.numero, usuario.complemento,
                                  usuario.bairro, usuario.cidade, usuario.uf))
    base.update(alteracoes)
    return DadosConta(**base)


class MinhaContaTest(TestCase):
    """RF003."""

    def setUp(self):
        self.morador = criar_morador(email="eu@teste.com")

    def test_alteracao_grava_valor_anterior_no_historico(self):
        ContaService.atualizar_minha_conta(self.morador, dados_conta(self.morador, nome="Nome Novo"))
        registro = HistoricoConta.objects.get(usuario=self.morador, campo="nome")
        self.assertEqual(registro.valor_novo, "Nome Novo")
        self.assertEqual(registro.responsavel, self.morador)

    def test_manter_o_proprio_email_nao_e_duplicidade(self):
        ContaService.atualizar_minha_conta(self.morador, dados_conta(self.morador))

    def test_email_de_outra_conta_e_recusado(self):
        criar_morador(email="outro@teste.com")
        with self.assertRaises(DadoJaCadastrado):
            ContaService.atualizar_minha_conta(self.morador, dados_conta(self.morador, email="outro@teste.com"))

    def test_trocar_senha_exige_senha_atual(self):
        with self.assertRaises(SenhaAtualIncorreta):
            ContaService.atualizar_minha_conta(self.morador, dados_conta(self.morador), senha_atual="errada1",
                                               nova_senha="nova12345")

    def test_trocar_senha_encerra_outras_sessoes(self):
        outro_aparelho = self.client_class()
        outro_aparelho.force_login(self.morador)
        self.client.force_login(self.morador)
        resposta = self.client.post(reverse("contas:minha_conta"), {
            "nome": self.morador.nome, "telefone": "(82) 98888-1234", "email": self.morador.email, "cep": "57000-000",
            "logradouro": "Rua das Acácias", "numero": "10", "bairro": "Jardim", "cidade": "Maceió", "uf": "AL",
            "senha_atual": SENHA, "nova_senha": "novaSenha9", "confirmar_nova_senha": "novaSenha9",
        })
        self.assertRedirects(resposta, reverse("contas:minha_conta"))
        self.assertEqual(self.client.get(reverse("ocorrencias:inicio")).status_code, 200)
        self.assertEqual(outro_aparelho.get(reverse("ocorrencias:inicio")).status_code, 302)

    def test_formulario_nao_altera_cpf(self):
        self.client.force_login(self.morador)
        cpf = self.morador.cpf
        self.client.post(reverse("contas:minha_conta"), {"cpf": "52998224725", "nome": "X"})
        self.morador.refresh_from_db()
        self.assertEqual(self.morador.cpf, cpf)

    def test_foto_so_para_titular_e_central(self):
        outro = criar_morador()
        self.client.force_login(outro)
        self.assertEqual(self.client.get(reverse("contas:foto", args=[self.morador.codigo])).status_code, 404)
        self.client.force_login(criar_central())
        self.assertEqual(self.client.get(reverse("contas:foto", args=[self.morador.codigo])).status_code, 200)


class GerenciarUsuariosTest(TestCase):
    """RF011 e RS010."""

    def setUp(self):
        self.central = criar_central()
        self.morador = criar_morador()
        self.client.force_login(self.central)

    def test_lista_mostra_cpf_mascarado(self):
        resposta = self.client.get(reverse("contas:usuarios"))
        cpf = self.morador.cpf
        self.assertContains(resposta, f"***.{cpf[3:6]}.{cpf[6:9]}-**")
        self.assertNotContains(resposta, f"{cpf[:3]}.{cpf[3:6]}")

    def test_pesquisa_pelo_cpf_completo(self):
        pagina = UsuarioService.listar(busca=self.morador.cpf)
        self.assertEqual(list(pagina), [self.morador])

    def test_nao_inativa_a_propria_conta(self):
        segunda = criar_central(nome="Outra Central")
        with self.assertRaisesMessage(OperacaoNaoPermitida, "própria conta"):
            UsuarioService.alterar_situacao(self.central.codigo, ativa=False, responsavel=self.central)
        self.assertTrue(segunda.is_active)

    def test_nao_inativa_a_ultima_central_ativa(self):
        segunda = criar_central(nome="Outra Central")
        UsuarioService.alterar_situacao(segunda.codigo, ativa=False, responsavel=self.central)
        terceira = criar_central(nome="Terceira")
        UsuarioService.alterar_situacao(self.central.codigo, ativa=False, responsavel=terceira)
        with self.assertRaisesMessage(OperacaoNaoPermitida, "última conta ativa"):
            UsuarioService.alterar_situacao(terceira.codigo, ativa=False, responsavel=segunda)

    def test_inativar_morador_grava_historico_e_auditoria(self):
        resposta = self.client.post(reverse("contas:usuario_situacao", args=[self.morador.codigo]), {"situacao": "INATIVA"})
        self.assertRedirects(resposta, reverse("contas:usuarios"))
        self.morador.refresh_from_db()
        self.assertFalse(self.morador.is_active)
        self.assertTrue(HistoricoConta.objects.filter(usuario=self.morador, operacao="SITUACAO").exists())
        self.assertTrue(RegistroAuditoria.objects.filter(evento=Evento.SITUACAO_ALTERADA).exists())

    def test_nova_conta_da_central_com_senha_exibida_uma_vez(self):
        resposta = self.client.post(reverse("contas:usuario_novo"), {
            "nome": "Fernanda Araújo", "cpf": "529.982.247-25", "telefone": "(82) 99999-0000", "email": "f@central.com",
        })
        self.assertRedirects(resposta, reverse("contas:senha_temporaria"), fetch_redirect_response=False)
        primeira = self.client.get(reverse("contas:senha_temporaria"))
        self.assertContains(primeira, "Senha temporária de")
        segunda = self.client.get(reverse("contas:senha_temporaria"))
        self.assertRedirects(segunda, reverse("contas:usuarios"))
        nova = Usuario.objects.get(email="f@central.com")
        self.assertEqual(nova.perfil, Perfil.CENTRAL)
        self.assertTrue(nova.deve_trocar_senha)
        self.assertTrue(RegistroAuditoria.objects.filter(evento=Evento.CONTA_CENTRAL_CRIADA).exists())

    def test_primeiro_acesso_obriga_troca_de_senha(self):
        nova, senha = UsuarioService.criar_central(nome="Nova", cpf="52998224725", email="n@c.com",
                                                   telefone="82999990000", responsavel=self.central)
        cliente = self.client_class()
        cliente.post(reverse("contas:entrar_central"), {"identificador": "n@c.com", "senha": senha})
        self.assertRedirects(cliente.get(reverse("ocorrencias:central_lista")), reverse("contas:trocar_senha"))
        cliente.post(reverse("contas:trocar_senha"), {"nova_senha": "minhaSenha1", "confirmar_nova_senha": "minhaSenha1"})
        self.assertEqual(cliente.get(reverse("ocorrencias:central_lista")).status_code, 200)

    def test_edicao_pela_central_valida_cpf_de_outra_conta(self):
        outro = criar_morador()
        with self.assertRaises(DadoJaCadastrado):
            UsuarioService.atualizar(self.morador.codigo, DadosIdentificacao(
                nome="X Y", cpf=outro.cpf, email=self.morador.email, telefone="82988881234",
                data_nascimento=self.morador.data_nascimento, sexo="OUTRO"), responsavel=self.central)

    def test_morador_nao_gerencia_usuarios(self):
        self.client.force_login(self.morador)
        self.assertEqual(self.client.get(reverse("contas:usuarios")).status_code, 403)
        self.assertEqual(self.client.post(reverse("contas:usuario_situacao", args=[self.central.codigo]),
                                          {"situacao": "INATIVA"}).status_code, 403)
