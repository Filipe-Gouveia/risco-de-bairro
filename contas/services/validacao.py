"""Regras de identificação compartilhadas pelo cadastro, pela conta e pela gestão de usuários."""

from datetime import date

from django.contrib.auth import get_user_model
from django.utils import timezone

from contas.dominio.documentos import Cpf, Telefone
from contas.dominio.senhas import PoliticaDeSenha
from contas.exceptions import DadoInvalido, DadoJaCadastrado
from core.dominio.datas import idade_em

IDADE_MINIMA = 18


class ValidadorDeIdentificacao:
    """Valida no servidor os dados do RF001, mesmo que a tela já tenha validado (RNF016)."""

    def __init__(self, ignorar_usuario_id: int | None = None):
        # Na edição, os dados atuais da própria conta não contam como duplicidade (RF003 ⁴ e RF011 ¹).
        self._ignorar = ignorar_usuario_id

    def cpf(self, valor: str) -> str:
        try:
            cpf = Cpf(valor)
        except ValueError as exc:
            raise DadoInvalido("CPF inválido.", campo="cpf") from exc
        if self._existe(cpf=cpf.digitos):
            raise DadoJaCadastrado("Este CPF já está cadastrado.", campo="cpf")
        return cpf.digitos

    def email(self, valor: str) -> str:
        email = valor.strip().lower()
        if self._existe(email=email):
            raise DadoJaCadastrado("Este e-mail já está em uso por outra conta.", campo="email")
        return email

    @staticmethod
    def telefone(valor: str) -> str:
        try:
            return Telefone(valor).digitos
        except ValueError as exc:
            raise DadoInvalido(str(exc), campo="telefone") from exc

    @staticmethod
    def data_nascimento(valor: date) -> date:
        hoje = timezone.localdate()
        if valor > hoje:
            raise DadoInvalido("A data de nascimento não pode ser futura.", campo="data_nascimento")
        if idade_em(valor, hoje) < IDADE_MINIMA:
            raise DadoInvalido("O cadastro é permitido somente para maiores de 18 anos.", campo="data_nascimento")
        return valor

    @staticmethod
    def senha(valor: str, campo: str = "senha") -> str:
        problemas = PoliticaDeSenha().problemas(valor)
        if problemas:
            raise DadoInvalido(" ".join(problemas), campo=campo)
        return valor

    def _existe(self, **filtro) -> bool:
        consulta = get_user_model().objects.filter(**filtro)
        if self._ignorar:
            consulta = consulta.exclude(pk=self._ignorar)
        return consulta.exists()
