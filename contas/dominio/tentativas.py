"""Limite de tentativas malsucedidas (RS001 e RS002)."""

from datetime import datetime, timedelta


class LimiteDeTentativas:
    """Após 5 falhas em 15 minutos, bloqueia novas tentativas por 15 minutos.

    Recebe apenas os horários das falhas, sem conhecer o banco: a regra pode
    ser testada isoladamente.
    """

    def __init__(self, maximo: int = 5, janela: timedelta = timedelta(minutes=15),
                 bloqueio: timedelta = timedelta(minutes=15)):
        self.maximo = maximo
        self.janela = janela
        self.bloqueio = bloqueio

    @property
    def periodo_de_consulta(self) -> timedelta:
        """Até quando é preciso olhar para trás para decidir um bloqueio."""
        return self.janela + self.bloqueio

    def bloqueado_ate(self, falhas: list[datetime], agora: datetime) -> datetime | None:
        """Devolve o fim do bloqueio em vigor, ou None se o acesso está liberado."""
        falhas = sorted(f for f in falhas if f <= agora)
        fim_do_bloqueio = None
        inicio_contagem = 0
        for i in range(len(falhas)):
            # As falhas que acontecem durante um bloqueio não iniciam uma nova contagem.
            if fim_do_bloqueio and falhas[i] < fim_do_bloqueio:
                inicio_contagem = i + 1
                continue
            primeira = i - self.maximo + 1
            if primeira >= inicio_contagem and falhas[i] - falhas[primeira] <= self.janela:
                fim_do_bloqueio = falhas[i] + self.bloqueio
                inicio_contagem = i + 1
        if fim_do_bloqueio and agora < fim_do_bloqueio:
            return fim_do_bloqueio
        return None

    def esta_bloqueado(self, falhas: list[datetime], agora: datetime) -> bool:
        return self.bloqueado_ate(falhas, agora) is not None
