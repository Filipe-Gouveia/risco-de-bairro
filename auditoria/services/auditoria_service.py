import logging

from auditoria.models import RegistroAuditoria, Resultado

logger = logging.getLogger("seguranca")


class AuditoriaService:
    """Grava os eventos de segurança (RNF004) e os repassa ao registro técnico."""

    @staticmethod
    def registrar(evento: str, resultado: str = Resultado.SUCESSO, *, usuario=None, origem: str = "",
                  detalhe: str = "") -> RegistroAuditoria:
        # Quebras de linha são neutralizadas para não forjar linhas no registro (OWASP A09).
        detalhe = " ".join(str(detalhe).split())[:300]
        registro = RegistroAuditoria.objects.create(
            usuario=usuario if usuario is not None and usuario.pk else None,
            perfil=getattr(usuario, "perfil", "") or "",
            evento=evento,
            resultado=resultado,
            detalhe=detalhe,
            origem=(origem or "")[:45],
        )
        logger.info("auditoria evento=%s resultado=%s usuario=%s", evento, resultado, registro.usuario_id or "-")
        return registro
