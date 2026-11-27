"""Configurações do projeto Riscos de Bairro."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# As credenciais ficam no arquivo .env, fora do código e do Git (RS011).
load_dotenv(BASE_DIR / ".env")


def _env_bool(nome: str, padrao: str = "0") -> bool:
    return os.environ.get(nome, padrao).strip() in {"1", "true", "True", "sim"}


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if SECRET_KEY:
    DEBUG = _env_bool("DJANGO_DEBUG")
else:
    # Sem chave definida, o projeto só roda em desenvolvimento, com uma chave temporária.
    from django.core.management.utils import get_random_secret_key

    SECRET_KEY = get_random_secret_key()
    DEBUG = True

ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()
]
if DEBUG:
    ALLOWED_HOSTS += ["testserver"]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "auditoria",
    "contas",
    "ocorrencias",
    "notificacoes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "contas.middleware.TrocaDeSenhaObrigatoriaMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.CabecalhosDeSegurancaMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "notificacoes.context_processors.notificacoes_nao_lidas",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "riscos_bairro"),
        "USER": os.environ.get("DB_USER", "riscos_admin"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Usuário e autenticação (ADR 0002 e RF002)
AUTH_USER_MODEL = "contas.Usuario"
AUTHENTICATION_BACKENDS = ["contas.backends.CpfOuEmailBackend"]
LOGIN_URL = "contas:entrar"

# Senhas com Argon2 e salt exclusivo por usuário (RS003)
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "contas.validators.LetrasENumerosValidator"},
]

# Sessão: expira após 30 minutos sem uso (RF002 ⁵ e RS004)
SESSION_COOKIE_AGE = 30 * 60
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

# HTTPS fora do desenvolvimento (RNF003)
if not DEBUG:
    SECURE_SSL_REDIRECT = _env_bool("DJANGO_SSL_REDIRECT", "1")
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

LANGUAGE_CODE = "pt-br"
# Horário oficial de Brasília (UTC−3), sem depender do relógio do usuário (RNF017)
TIME_ZONE = "America/Maceio"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Arquivos enviados ficam fora das pastas públicas e só são entregues por views
# que verificam as permissões (RS007). Não existe MEDIA_URL de propósito.
MEDIA_ROOT = BASE_DIR / "arquivos_privados"
# Permite o envio de até 5 evidências (vídeos de até 45 MB) em uma requisição.
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# Mapa (RF004 e RF014) e conversão de endereços (RNF019)
MAPA_CENTRO = (
    float(os.environ.get("MAPA_CENTRO_LAT", "-9.6498")),
    float(os.environ.get("MAPA_CENTRO_LNG", "-35.7089")),
)
MAPA_ZOOM = int(os.environ.get("MAPA_ZOOM", "15"))
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_USER_AGENT = os.environ.get("NOMINATIM_USER_AGENT", "RiscosDeBairro/1.0 (projeto academico CESMAC)")
GEOCODIFICADOR = (
    "contas.dominio.geocodificacao.NominatimGeocodificador"
    if _env_bool("GEOCODIFICACAO_ATIVA", "1")
    else "contas.dominio.geocodificacao.GeocodificadorDesativado"
)

TEST_RUNNER = "core.testes.ExecutorDeTestes"

# Registro técnico: falhas de segurança vão para o console, sem senhas nem CPF (RS011)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simples": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simples"}},
    "loggers": {
        "seguranca": {"handlers": ["console"], "level": "INFO"},
        "geocodificacao": {"handlers": ["console"], "level": "WARNING"},
    },
}
