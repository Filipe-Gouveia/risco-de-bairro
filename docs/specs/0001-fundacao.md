# Spec 0001: Fundação do projeto

- **Status:** Implementado
- **Requisitos:** RNF001, RNF013, RNF017 e RS011 do [PRD 0001](../prd/0001-riscos-de-bairro.md)
- **Decisões:** [ADR 0001](../adr/0001-mvt-com-camada-de-service.md), [ADR 0002](../adr/0002-modelo-de-usuario-customizado.md), [ADR 0003](../adr/0003-postgresql-com-objetos-sql-versionados.md)

## Configurações (`core/settings.py`)

| Configuração | Valor |
|---|---|
| `.env` | Carregado com `python-dotenv`. Fica fora do Git (RS011 ²) |
| `SECRET_KEY` | `DJANGO_SECRET_KEY`. Sem ela, usa uma chave temporária com `DEBUG = True` |
| `DATABASES` | PostgreSQL, com as variáveis `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` e `DB_PORT` |
| `INSTALLED_APPS` | `core`, `auditoria`, `contas`, `ocorrencias` e `notificacoes`, sem `django.contrib.admin` |
| `AUTH_USER_MODEL` | `"contas.Usuario"` |
| `PASSWORD_HASHERS` | Argon2 primeiro (RS003) |
| `SESSION_COOKIE_AGE` | `1800`, com `SESSION_SAVE_EVERY_REQUEST = True` (30 minutos sem uso) |
| `LANGUAGE_CODE` / `TIME_ZONE` | `"pt-br"` / `"America/Maceio"` (UTC−3, RNF017) |
| `MEDIA_ROOT` | `arquivos_privados/`, sem `MEDIA_URL`. Os arquivos só saem pelas views com permissão (RS007 ²) |
| `TEST_RUNNER` | `core.testes.ExecutorDeTestes`: troca o geocodificador por um falso e usa um hash rápido |

## Estrutura

```text
core/        settings, urls, mixins de acesso, exceções, domínio compartilhado, migração dos objetos SQL
contas/      models/ dominio/ forms/ services/ views/ templates/ tests/ management/
ocorrencias/ models/ dominio/ forms/ services/ views/ templates/ tests/ management/
notificacoes/ models/ dominio/ forms/ services/ views/ templates/ tests/
auditoria/   models/ services/
banco/       script SQL da disciplina de Banco de Dados
templates/   base/ (base, morador, central) e parciais/
static/      css/site.css, js/, vendor/leaflet/
```

## Layouts

- `base/morador.html`: coluna de celular com até 430 px e navegação inferior (Início, Ocorrências, Mapa, Notificações e Conta), como no protótipo.
- `base/central.html`: menu lateral escuro com 232 px e o conteúdo à direita. A opção “Sair” envia um formulário POST com `{% csrf_token %}`.
- As cores dos status e dos riscos seguem o protótipo e sempre vêm acompanhadas do texto (RF006 ²).

## Segurança comum

- `CabecalhosDeSegurancaMiddleware` acrescenta a Content-Security-Policy e a Permissions-Policy (RS006 ⁴).
- `X_FRAME_OPTIONS = "DENY"`, `SECURE_CONTENT_TYPE_NOSNIFF` e cookies `HttpOnly`/`SameSite`. Os cookies também ficam `Secure` quando `DEBUG = False`.

## Teste de arquitetura

`core/tests/test_arquitetura.py` falha se:

1. uma classe de view do projeto não herdar de `django.views.View`;
2. alguma rota não apontar para uma view criada com `as_view()`;
3. um service mencionar `request`, `HttpRequest` ou `HttpResponse`.

## Critérios de aceite

- [x] `python manage.py check` não reporta problemas.
- [x] `python manage.py migrate` executa em um banco PostgreSQL novo.
- [x] O teste de arquitetura passa.
