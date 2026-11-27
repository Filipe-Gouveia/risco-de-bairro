from datetime import datetime, timedelta

from django.test import SimpleTestCase

from contas.dominio.documentos import Cpf, Telefone
from contas.dominio.perfis import PerfilCentral, PerfilMorador
from contas.dominio.senhas import GeradorDeSenhaTemporaria, PoliticaDeSenha
from contas.dominio.tentativas import LimiteDeTentativas


class CpfTest(SimpleTestCase):
    def test_cpf_valido_com_mascara(self):
        cpf = Cpf("529.982.247-25")
        self.assertEqual(cpf.digitos, "52998224725")
        self.assertEqual(cpf.formatado, "529.982.247-25")
        self.assertEqual(cpf.mascarado, "***.982.247-**")

    def test_digito_verificador_errado(self):
        with self.assertRaises(ValueError):
            Cpf("529.982.247-26")

    def test_digitos_repetidos(self):
        self.assertFalse(Cpf.eh_valido("111.111.111-11"))

    def test_digitos_ficam_encapsulados(self):
        cpf = Cpf("52998224725")
        with self.assertRaises(AttributeError):
            cpf.__digitos  # noqa: B018 – atributo privado não é acessível de fora


class TelefoneTest(SimpleTestCase):
    def test_formato(self):
        self.assertEqual(Telefone("82988881234").formatado, "(82) 98888-1234")

    def test_incompleto(self):
        with self.assertRaises(ValueError):
            Telefone("8298888")


class SenhaTest(SimpleTestCase):
    def test_politica(self):
        politica = PoliticaDeSenha()
        self.assertTrue(politica.aceita("abc12345"))
        self.assertFalse(politica.aceita("abcdefgh"))
        self.assertFalse(politica.aceita("1234567"))

    def test_senha_temporaria_segue_politica_e_formato(self):
        senha = GeradorDeSenhaTemporaria().gerar()
        self.assertRegex(senha, r"^[A-Za-z0-9]{3}-[A-Za-z0-9]{3}-[A-Za-z0-9]{3}$")
        self.assertTrue(PoliticaDeSenha().aceita(senha))


class LimiteDeTentativasTest(SimpleTestCase):
    """RS001: 5 falhas em 15 minutos bloqueiam por 15 minutos."""

    def setUp(self):
        self.agora = datetime(2026, 11, 24, 12, 0)
        self.limite = LimiteDeTentativas()

    def test_quatro_falhas_nao_bloqueiam(self):
        falhas = [self.agora - timedelta(minutes=m) for m in (1, 2, 3, 4)]
        self.assertFalse(self.limite.esta_bloqueado(falhas, self.agora))

    def test_cinco_falhas_bloqueiam(self):
        falhas = [self.agora - timedelta(minutes=m) for m in (1, 2, 3, 4, 5)]
        self.assertEqual(self.limite.bloqueado_ate(falhas, self.agora), self.agora - timedelta(minutes=1) + timedelta(minutes=15))

    def test_bloqueio_acaba_sozinho(self):
        falhas = [self.agora - timedelta(minutes=m) for m in (20, 21, 22, 23, 24)]
        self.assertFalse(self.limite.esta_bloqueado(falhas, self.agora))

    def test_falhas_espalhadas_nao_bloqueiam(self):
        falhas = [self.agora - timedelta(minutes=m) for m in (1, 5, 10, 16, 25)]
        self.assertFalse(self.limite.esta_bloqueado(falhas, self.agora))


class PerfisTest(SimpleTestCase):
    def test_cada_perfil_responde_do_seu_jeito(self):
        self.assertEqual(PerfilMorador().rota_inicial, "ocorrencias:inicio")
        self.assertEqual(PerfilCentral().rota_inicial, "ocorrencias:central_lista")
        self.assertTrue(PerfilCentral().pode_acessar("usuarios"))
        self.assertFalse(PerfilMorador().pode_acessar("usuarios"))
