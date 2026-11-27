from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend


class CpfOuEmailBackend(BaseBackend):
    """Autentica pelo CPF (só números) ou pelo e-mail (contém “@”) – RF002 ¹."""

    def authenticate(self, request, identificador=None, password=None, **kwargs):
        if not identificador or not password:
            return None
        modelo = get_user_model()
        filtro = self._filtro(identificador)
        usuario = modelo.objects.filter(**filtro).first() if filtro else None
        if usuario is None:
            # Calcula um hash mesmo sem conta, para o tempo de resposta não revelar se ela existe.
            modelo().set_password(password)
            return None
        if usuario.check_password(password) and usuario.is_active:
            return usuario
        return None

    @staticmethod
    def _filtro(identificador: str) -> dict | None:
        identificador = identificador.strip()
        if "@" in identificador:
            return {"email": identificador.lower()}
        digitos = "".join(c for c in identificador if c.isdigit())
        return {"cpf": digitos} if len(digitos) == 11 else None

    def get_user(self, user_id):
        # Contas inativadas perdem a sessão na próxima requisição (RS004 ³).
        return get_user_model().objects.filter(pk=user_id, is_active=True).first()
