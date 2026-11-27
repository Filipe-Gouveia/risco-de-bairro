from django.core.management.base import BaseCommand, CommandError

from contas.models import Perfil, Usuario
from contas.services import UsuarioService
from core.exceptions import ErroDeDominio


class Command(BaseCommand):
    help = "Cria a primeira conta da Central de Segurança, durante a implantação (RF011 ⁵)."

    def add_arguments(self, parser):
        parser.add_argument("--nome", required=True)
        parser.add_argument("--cpf", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--telefone", required=True)

    def handle(self, *args, **opcoes):
        if Usuario.objects.filter(perfil=Perfil.CENTRAL).exists():
            raise CommandError("Já existe conta da Central. As próximas são criadas pela tela “Novo usuário da Central”.")
        try:
            usuario, senha = UsuarioService.criar_central(
                nome=opcoes["nome"], cpf=opcoes["cpf"], email=opcoes["email"], telefone=opcoes["telefone"],
                responsavel=None,
            )
        except ErroDeDominio as erro:
            raise CommandError(erro.mensagem) from erro
        self.stdout.write(self.style.SUCCESS(f"Conta da Central criada para {usuario.nome}."))
        self.stdout.write(f"Senha temporária (exibida uma única vez): {senha}")
        self.stdout.write("A troca da senha será exigida no primeiro acesso.")
