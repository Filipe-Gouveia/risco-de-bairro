import hashlib

from django.utils import timezone

from contas.dominio.tentativas import LimiteDeTentativas
from contas.models import TentativaAcesso


class TentativasService:
    """Aplica o `LimiteDeTentativas` às tentativas gravadas no banco (RS001 e RS002)."""

    def __init__(self, tipo: str, limite: LimiteDeTentativas | None = None):
        self._tipo = tipo
        self._limite = limite or LimiteDeTentativas()

    @staticmethod
    def resumo(identificador: str) -> str:
        normalizado = identificador.strip().lower()
        if "@" not in normalizado:
            normalizado = "".join(c for c in normalizado if c.isdigit()) or normalizado
        return hashlib.sha256(normalizado.encode()).hexdigest() if normalizado else ""

    def bloqueado(self, *, identificador: str = "", origem: str = "") -> bool:
        agora = timezone.now()
        desde = agora - self._limite.periodo_de_consulta
        base = TentativaAcesso.objects.filter(tipo=self._tipo, sucesso=False, criado_em__gte=desde)
        criterios = []
        if identificador:
            criterios.append(base.filter(identificador_hash=self.resumo(identificador)))
        if origem:
            criterios.append(base.filter(origem=origem))
        return any(
            self._limite.esta_bloqueado(list(consulta.values_list("criado_em", flat=True)), agora)
            for consulta in criterios
        )

    def registrar(self, *, sucesso: bool, identificador: str = "", origem: str = "") -> None:
        TentativaAcesso.objects.create(
            tipo=self._tipo,
            identificador_hash=self.resumo(identificador) if identificador else "",
            origem=(origem or "")[:45],
            sucesso=sucesso,
        )
