from django.core.files.base import ContentFile
from django.db import transaction

from auditoria.models import Evento
from auditoria.services import AuditoriaService
from contas.exceptions import SenhaAtualIncorreta, UsuarioNaoEncontrado
from contas.models import HistoricoConta, OperacaoConta, Usuario
from contas.services.dados import DadosConta
from contas.services.geocodificacao_service import GeocodificacaoService
from contas.services.historico import aplicar_alteracoes
from contas.services.validacao import ValidadorDeIdentificacao
from core.dominio.arquivos import validador_de_foto

CAMPOS_DE_ENDERECO = ("cep", "logradouro", "numero", "complemento", "bairro", "cidade", "uf")


class ContaService:
    """“Minha conta” do morador (RF003) e troca obrigatória da senha temporária (RF011 ⁶)."""

    @staticmethod
    def atualizar_minha_conta(usuario: Usuario, dados: DadosConta, *, nova_foto=None, senha_atual: str = "",
                              nova_senha: str = "") -> bool:
        """Atualiza os campos editáveis. Devolve True quando a senha também foi alterada."""
        validador = ValidadorDeIdentificacao(ignorar_usuario_id=usuario.pk)
        novos = {
            "nome": dados.nome.strip(),
            "email": validador.email(dados.email),
            "telefone": validador.telefone(dados.telefone),
            "cep": "".join(c for c in dados.endereco.cep if c.isdigit()),
            "logradouro": dados.endereco.logradouro,
            "numero": dados.endereco.numero,
            "complemento": dados.endereco.complemento,
            "bairro": dados.endereco.bairro,
            "cidade": dados.endereco.cidade,
            "uf": dados.endereco.uf.upper(),
        }
        trocar_senha = bool(nova_senha)
        if trocar_senha:
            if not usuario.check_password(senha_atual):
                raise SenhaAtualIncorreta()
            validador.senha(nova_senha, campo="nova_senha")
        arquivo = validador_de_foto().validar(nova_foto) if nova_foto else None

        with transaction.atomic():
            alterados = aplicar_alteracoes(usuario, novos, responsavel=usuario)
            if arquivo:
                usuario.foto.save(f"foto.{arquivo.extensao}", ContentFile(arquivo.conteudo), save=False)
                HistoricoConta.objects.create(
                    usuario=usuario, responsavel=usuario, operacao=OperacaoConta.ALTERACAO,
                    campo="foto", valor_novo="Foto substituída",
                )
            if trocar_senha:
                usuario.set_password(nova_senha)
                HistoricoConta.objects.create(
                    usuario=usuario, responsavel=usuario, operacao=OperacaoConta.SENHA, campo="senha"
                )
            usuario.save()
        if trocar_senha:
            AuditoriaService.registrar(Evento.SENHA_ALTERADA, usuario=usuario)
        if alterados & set(CAMPOS_DE_ENDERECO):
            GeocodificacaoService().atualizar_residencia(usuario)
        return trocar_senha

    @staticmethod
    def trocar_senha_temporaria(usuario: Usuario, nova_senha: str) -> None:
        ValidadorDeIdentificacao.senha(nova_senha, campo="nova_senha")
        with transaction.atomic():
            usuario.set_password(nova_senha)
            usuario.deve_trocar_senha = False
            usuario.save(update_fields=["password", "deve_trocar_senha", "atualizado_em"])
            HistoricoConta.objects.create(
                usuario=usuario, responsavel=usuario, operacao=OperacaoConta.SENHA, campo="senha",
                valor_novo="Senha temporária substituída",
            )
        AuditoriaService.registrar(Evento.SENHA_ALTERADA, usuario=usuario, detalhe="primeiro acesso")

    @staticmethod
    def obter_foto(codigo, solicitante: Usuario):
        """Arquivo da foto, só para o titular ou para a Central (RS005 ³ e RS007 ²)."""
        usuario = Usuario.objects.filter(codigo=codigo).only("id", "foto").first()
        if usuario is None or not usuario.foto:
            raise UsuarioNaoEncontrado()
        if usuario.pk != solicitante.pk and not solicitante.eh_central:
            raise UsuarioNaoEncontrado()
        return usuario.foto
