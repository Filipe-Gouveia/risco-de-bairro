from django.utils import timezone

from contas.dominio.geocodificacao import EnderecoResidencial, Geocodificador, geocodificador_configurado


class GeocodificacaoService:
    """Converte o endereço da residência em coordenadas e as guarda na conta (RNF019)."""

    def __init__(self, geocodificador: Geocodificador | None = None):
        self._geocodificador = geocodificador or geocodificador_configurado()

    def atualizar_residencia(self, usuario) -> bool:
        """Grava as coordenadas da residência. Devolve False se não foi possível obtê-las."""
        if not usuario.eh_morador or not usuario.logradouro:
            return False
        endereco = EnderecoResidencial(
            logradouro=usuario.logradouro,
            numero=usuario.numero,
            bairro=usuario.bairro,
            cidade=usuario.cidade,
            uf=usuario.uf,
            cep=usuario.cep,
        )
        coordenada = self._geocodificador.buscar(endereco)
        if coordenada is None:
            usuario.residencia_latitude = usuario.residencia_longitude = None
            usuario.geocodificado_em = None
        else:
            usuario.residencia_latitude, usuario.residencia_longitude = coordenada.como_decimais()
            usuario.geocodificado_em = timezone.now()
        usuario.save(update_fields=["residencia_latitude", "residencia_longitude", "geocodificado_em"])
        return coordenada is not None

    def atualizar_pendentes(self, limite: int = 100) -> int:
        """Tenta de novo as residências sem coordenadas (comando `geocodificar_residencias`)."""
        from contas.models import Perfil, Usuario

        pendentes = Usuario.objects.filter(
            perfil=Perfil.MORADOR, is_active=True, residencia_latitude__isnull=True
        ).order_by("id")[:limite]
        return sum(1 for usuario in pendentes if self.atualizar_residencia(usuario))
