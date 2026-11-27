from django.core.paginator import Page, Paginator
from django.db import transaction
from django.db.models import Q

from auditoria.models import Evento
from auditoria.services import AuditoriaService
from contas.dominio.senhas import GeradorDeSenhaTemporaria
from contas.exceptions import OperacaoNaoPermitida, UsuarioNaoEncontrado
from contas.models import HistoricoConta, OperacaoConta, Perfil, Usuario
from contas.services.dados import DadosIdentificacao
from contas.services.historico import aplicar_alteracoes
from contas.services.validacao import ValidadorDeIdentificacao

POR_PAGINA = 20


class UsuarioService:
    """Gerenciamento de usuários pela Central de Segurança (RF011)."""

    @staticmethod
    def listar(*, busca: str = "", perfil: str = "", situacao: str = "", pagina=1) -> Page:
        consulta = Usuario.objects.all().order_by("nome")
        busca = (busca or "").strip()
        if busca:
            digitos = "".join(c for c in busca if c.isdigit())
            filtro = Q(nome__icontains=busca) | Q(email__icontains=busca)
            if digitos:
                filtro |= Q(cpf__contains=digitos)
            consulta = consulta.filter(filtro)
        if perfil in Perfil.values:
            consulta = consulta.filter(perfil=perfil)
        if situacao == "ATIVA":
            consulta = consulta.filter(is_active=True)
        elif situacao == "INATIVA":
            consulta = consulta.filter(is_active=False)
        return Paginator(consulta, POR_PAGINA).get_page(pagina)

    @staticmethod
    def obter(codigo) -> Usuario:
        usuario = Usuario.objects.filter(codigo=codigo).first()
        if usuario is None:
            raise UsuarioNaoEncontrado()
        return usuario

    @staticmethod
    def historico(usuario: Usuario, limite: int = 30):
        return usuario.historico.select_related("responsavel").all()[:limite]

    @classmethod
    def atualizar(cls, codigo, dados: DadosIdentificacao, responsavel: Usuario) -> Usuario:
        usuario = cls.obter(codigo)
        validador = ValidadorDeIdentificacao(ignorar_usuario_id=usuario.pk)
        novos = {
            "nome": dados.nome.strip(),
            "cpf": validador.cpf(dados.cpf),
            "email": validador.email(dados.email),
            "telefone": validador.telefone(dados.telefone),
        }
        # Data de nascimento e sexo só existem nas contas de Morador (RF011 ¹).
        if usuario.eh_morador:
            novos["data_nascimento"] = validador.data_nascimento(dados.data_nascimento)
            novos["sexo"] = dados.sexo
        with transaction.atomic():
            alterados = aplicar_alteracoes(usuario, novos, responsavel=responsavel)
            usuario.save()
        if alterados:
            AuditoriaService.registrar(
                Evento.CONTA_ALTERADA, usuario=responsavel, detalhe=f"conta {usuario.codigo}: {', '.join(sorted(alterados))}"
            )
        return usuario

    @classmethod
    def alterar_situacao(cls, codigo, *, ativa: bool, responsavel: Usuario) -> Usuario:
        with transaction.atomic():
            usuario = Usuario.objects.select_for_update().filter(codigo=codigo).first()
            if usuario is None:
                raise UsuarioNaoEncontrado()
            if usuario.is_active == ativa:
                return usuario
            if not ativa:
                cls._verificar_inativacao(usuario, responsavel)
            usuario.is_active = ativa
            usuario.save(update_fields=["is_active", "atualizado_em"])
            HistoricoConta.objects.create(
                usuario=usuario, responsavel=responsavel, operacao=OperacaoConta.SITUACAO, campo="situacao",
                valor_anterior="Inativa" if ativa else "Ativa", valor_novo="Ativa" if ativa else "Inativa",
            )
        AuditoriaService.registrar(
            Evento.SITUACAO_ALTERADA, usuario=responsavel,
            detalhe=f"conta {usuario.codigo} {'ativada' if ativa else 'inativada'}",
        )
        return usuario

    @staticmethod
    def _verificar_inativacao(usuario: Usuario, responsavel: Usuario) -> None:
        if usuario.pk == responsavel.pk:
            raise OperacaoNaoPermitida("Você não pode inativar a própria conta.")
        if usuario.eh_central:
            # Trava as contas ativas da Central para que duas inativações simultâneas não zerem a lista.
            ativas = list(
                Usuario.objects.select_for_update().filter(perfil=Perfil.CENTRAL, is_active=True).values_list("pk", flat=True)
            )
            if ativas == [usuario.pk]:
                raise OperacaoNaoPermitida("Não é possível inativar a última conta ativa da Central de Segurança.")

    @staticmethod
    def criar_central(*, nome: str, cpf: str, email: str, telefone: str, responsavel: Usuario | None):
        """Cria a conta da Central e devolve (usuário, senha temporária) – RF011 ⁵ e ⁶.

        `responsavel` é None apenas na criação da primeira conta, durante a implantação.
        """
        validador = ValidadorDeIdentificacao()
        senha = GeradorDeSenhaTemporaria().gerar()
        with transaction.atomic():
            usuario = Usuario(
                perfil=Perfil.CENTRAL,
                nome=nome.strip(),
                cpf=validador.cpf(cpf),
                email=validador.email(email),
                telefone=validador.telefone(telefone),
                deve_trocar_senha=True,
            )
            usuario.set_password(senha)
            usuario.save()
            HistoricoConta.objects.create(
                usuario=usuario, responsavel=responsavel or usuario, operacao=OperacaoConta.CRIACAO_CENTRAL,
                valor_novo="Conta da Central criada" if responsavel else "Primeira conta criada na implantação",
            )
        AuditoriaService.registrar(
            Evento.CONTA_CENTRAL_CRIADA, usuario=responsavel or usuario, detalhe=f"conta {usuario.codigo}"
        )
        return usuario, senha
