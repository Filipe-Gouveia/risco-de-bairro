from django.core.files.base import ContentFile
from django.db import transaction

from auditoria.models import Evento, Resultado
from auditoria.services import AuditoriaService
from contas.exceptions import DadoJaCadastrado, MuitasTentativas
from contas.models import HistoricoConta, OperacaoConta, Perfil, TipoTentativa, Usuario
from contas.services.dados import DadosMorador
from contas.services.geocodificacao_service import GeocodificacaoService
from contas.services.tentativas_service import TentativasService
from contas.services.validacao import ValidadorDeIdentificacao
from core.dominio.arquivos import validador_de_foto


class CadastroService:
    """Cadastro do morador (RF001), com limite de tentativas por origem (RS002)."""

    @staticmethod
    def cadastrar_morador(dados: DadosMorador, foto, origem: str = "") -> Usuario:
        tentativas = TentativasService(TipoTentativa.CADASTRO)
        if tentativas.bloqueado(origem=origem):
            AuditoriaService.registrar(Evento.CADASTRO_BLOQUEADO, Resultado.NEGADO, origem=origem)
            raise MuitasTentativas()

        validador = ValidadorDeIdentificacao()
        try:
            cpf = validador.cpf(dados.cpf)
            email = validador.email(dados.email)
        except DadoJaCadastrado:
            # Só as recusas por duplicidade contam, pois são elas que permitem descobrir contas (RS002).
            tentativas.registrar(sucesso=False, origem=origem)
            raise
        telefone = validador.telefone(dados.telefone)
        nascimento = validador.data_nascimento(dados.data_nascimento)
        validador.senha(dados.senha)
        arquivo = validador_de_foto().validar(foto)

        with transaction.atomic():
            usuario = Usuario(
                perfil=Perfil.MORADOR,
                nome=dados.nome.strip(),
                cpf=cpf,
                email=email,
                telefone=telefone,
                data_nascimento=nascimento,
                sexo=dados.sexo,
                cep="".join(c for c in dados.endereco.cep if c.isdigit()),
                logradouro=dados.endereco.logradouro,
                numero=dados.endereco.numero,
                complemento=dados.endereco.complemento,
                bairro=dados.endereco.bairro,
                cidade=dados.endereco.cidade,
                uf=dados.endereco.uf.upper(),
            )
            usuario.set_password(dados.senha)
            usuario.foto.save(f"foto.{arquivo.extensao}", ContentFile(arquivo.conteudo), save=False)
            usuario.save()
            HistoricoConta.objects.create(
                usuario=usuario, responsavel=usuario, operacao=OperacaoConta.CADASTRO, valor_novo="Conta criada"
            )
        tentativas.registrar(sucesso=True, origem=origem)
        GeocodificacaoService().atualizar_residencia(usuario)
        return usuario
