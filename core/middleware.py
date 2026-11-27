class CabecalhosDeSegurancaMiddleware:
    """Acrescenta a Content-Security-Policy às respostas (RS006 ⁴).

    Os scripts e estilos vêm do próprio sistema (inclusive a biblioteca Leaflet,
    guardada em static/vendor). Só os blocos do mapa do OpenStreetMap, a fonte
    Inter e a consulta de CEP vêm de fora.
    """

    POLITICA = "; ".join(
        [
            "default-src 'self'",
            "script-src 'self'",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com",
            "img-src 'self' data: blob: https://*.tile.openstreetmap.org",
            "connect-src 'self' https://viacep.com.br",
            "media-src 'self' blob:",
            "object-src 'none'",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resposta = self.get_response(request)
        resposta.setdefault("Content-Security-Policy", self.POLITICA)
        resposta.setdefault("Permissions-Policy", "geolocation=(self), camera=(), microphone=()")
        return resposta
