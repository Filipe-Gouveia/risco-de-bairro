from django.core.management.base import BaseCommand

from ocorrencias.services import RetencaoService


class Command(BaseCommand):
    help = "Aplica os prazos de retenção do RNF007. Agende para rodar uma vez por dia."

    def handle(self, *args, **opcoes):
        r = RetencaoService().aplicar()
        self.stdout.write(self.style.SUCCESS(
            f"Ocorrências resumidas: {r.ocorrencias_resumidas} · anonimizadas: {r.ocorrencias_anonimizadas} · "
            f"notificações eliminadas: {r.notificacoes_eliminadas} · registros de auditoria eliminados: "
            f"{r.auditoria_eliminada}"
        ))
