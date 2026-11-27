from django.conf import settings
from django.test.runner import DiscoverRunner


class ExecutorDeTestes(DiscoverRunner):
    """Executa os testes sem acessar serviços externos e com hash de senha rápido.

    Os testes nunca chamam o Nominatim: o geocodificador é trocado por um falso,
    que devolve coordenadas fixas (polimorfismo, ver `contas.dominio.geocodificacao`).
    """

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        settings.GEOCODIFICADOR = "contas.dominio.geocodificacao.GeocodificadorFalso"
        settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
        settings.MEDIA_ROOT = settings.BASE_DIR / "arquivos_privados" / "testes"
