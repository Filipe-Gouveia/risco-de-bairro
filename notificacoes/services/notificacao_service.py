from django.core.paginator import Page, Paginator
from django.utils import timezone

from notificacoes.exceptions import NotificacaoNaoEncontrada
from notificacoes.models import Notificacao, TipoNotificacao
from ocorrencias.models import StatusOcorrencia

POR_PAGINA = 20


class NotificacaoService:
    """Central de notificações no aplicativo (RF009 ⁵ e ⁶)."""

    @staticmethod
    def notificar_status(ocorrencia, status_novo: str) -> Notificacao:
        """Avisa o morador de cada mudança de status (RF009 ¹ e RF010 ⁶).

        O texto traz só o protocolo e o status, sem observações internas (RS008 ³).
        """
        rotulo = StatusOcorrencia(status_novo).label
        return Notificacao.objects.create(
            destinatario_id=ocorrencia.morador_id,
            tipo=TipoNotificacao.STATUS,
            ocorrencia=ocorrencia,
            mensagem=f"A ocorrência {ocorrencia.protocolo} foi atualizada para {rotulo}.",
            status_novo=status_novo,
            risco=getattr(getattr(ocorrencia, "analise", None), "risco", "") or "",
        )

    @staticmethod
    def listar(usuario, *, somente_nao_lidas: bool = False, pagina=1) -> Page:
        consulta = Notificacao.objects.filter(destinatario=usuario).select_related("ocorrencia", "alerta")
        if somente_nao_lidas:
            consulta = consulta.filter(lida=False)
        return Paginator(consulta, POR_PAGINA).get_page(pagina)

    @staticmethod
    def contar_nao_lidas(usuario) -> int:
        return Notificacao.objects.filter(destinatario=usuario, lida=False).count()

    @staticmethod
    def alertas_recentes(usuario, limite: int = 1):
        return list(
            Notificacao.objects.filter(destinatario=usuario, tipo=TipoNotificacao.ALERTA).select_related("alerta")[:limite]
        )

    @staticmethod
    def marcar_como_lida(codigo, usuario) -> Notificacao:
        # O filtro pelo destinatário impede marcar a notificação de outra pessoa (RS005 ³).
        notificacao = Notificacao.objects.filter(codigo=codigo, destinatario=usuario).first()
        if notificacao is None:
            raise NotificacaoNaoEncontrada()
        if not notificacao.lida:
            notificacao.lida = True
            notificacao.lida_em = timezone.now()
            notificacao.save(update_fields=["lida", "lida_em"])
        return notificacao

    @staticmethod
    def marcar_todas_como_lidas(usuario) -> int:
        return Notificacao.objects.filter(destinatario=usuario, lida=False).update(lida=True, lida_em=timezone.now())
