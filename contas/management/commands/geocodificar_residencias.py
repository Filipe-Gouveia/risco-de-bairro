from django.core.management.base import BaseCommand

from contas.services import GeocodificacaoService


class Command(BaseCommand):
    help = "Busca as coordenadas das residências que ainda não têm (Nominatim, 1 consulta por segundo)."

    def add_arguments(self, parser):
        parser.add_argument("--limite", type=int, default=100)

    def handle(self, *args, **opcoes):
        total = GeocodificacaoService().atualizar_pendentes(limite=opcoes["limite"])
        self.stdout.write(self.style.SUCCESS(f"{total} residência(s) com coordenadas atualizadas."))
