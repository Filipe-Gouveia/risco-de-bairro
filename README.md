# Riscos de Bairro

Sistema de Gerenciamento de Riscos de Bairro: os moradores registram situações de risco, e a Central de Segurança analisa, classifica, atende e avisa a vizinhança.

**Centro Universitário CESMAC · Sistemas de Informação · 4º período, Turma A**
**Equipe:** Filipe Castelo Branco Gouveia e Oton Camilo de Moura Vasco Farias
**Cliente:** Prof. Mozart Melo

**Tecnologias:** Python 3.12+, Django 6.1 (ORM), PostgreSQL 16, Leaflet + OpenStreetMap.

## Funcionalidades

Cada funcionalidade tem o fluxo completo na tela, grava no PostgreSQL e aplica as regras de negócio do Documento de Requisitos v2.5:

| # | Funcionalidade | Requisitos | Perfil |
|---|---|---|---|
| 1 | Cadastro de morador com CEP automático, foto e verificação de idade, CPF e e-mail | RF001 | Público |
| 2 | Acesso por CPF ou e-mail, com bloqueio após 5 tentativas e sessão de 30 minutos | RF002 | Todos |
| 3 | Minha conta, com histórico das alterações e troca de senha | RF003 | Morador |
| 4 | Registro de ocorrência com mapa, localização, até 5 evidências e protocolo sequencial | RF004 | Morador |
| 5 | Minhas ocorrências e detalhes, com filtros e linha do tempo | RF005, RF006 | Morador |
| 6 | Lista de ocorrências da Central, com filtros combinados | RF005, RF007 | Central |
| 7 | Análise e classificação de risco, com observações internas | RF008 | Central |
| 8 | Atualização de status com notificação automática ao morador | RF010, RF009 | Central |
| 9 | Alertas para moradores a até 500 m, ou para o bairro, e central de notificações | RF009 | Central e Morador |
| 10 | Gestão de usuários: criar conta da Central, editar, ativar e inativar | RF011 | Central |
| 11 | Histórico de ocorrências, lido de uma visão do banco | RF012 | Central |
| 12 | Denúncias falsas | RF013 | Central |
| 13 | Mapa de calor do morador e mapa com marcadores da Central | RF014 | Os dois |

## Como rodar (Windows)

1. Instale o [Python 3.12+](https://www.python.org/downloads/) e tenha o servidor PostgreSQL (13 ou mais recente) instalado. O DBeaver é usado para abrir e administrar o banco.
2. Crie o banco: no DBeaver, na conexão do usuário `postgres`, abra `banco/00_criar_banco.sql` e aperte **Alt+X** (*Executar script*). O passo a passo completo, com os menus do DBeaver, está em [`banco/README.md`](banco/README.md).

3. Prepare o projeto:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   ```

4. Edite o `.env`: coloque em `DB_PASSWORD` a senha da conta `riscos_admin` (a de exemplo é `TroqueEstaSenha_Admin1`).
5. Crie as tabelas, os gatilhos, os índices e as visões (depois disso, rode `banco/05_usuarios_e_permissoes.sql` no DBeaver, no banco `riscos_bairro`, com Alt+X):

   ```powershell
   python manage.py migrate
   ```

6. Escolha um dos caminhos:
   - **dados fictícios para demonstração:** `python manage.py popular_dados_ficticios`;
   - **somente a primeira conta da Central:** `python manage.py criar_central_inicial --nome "..." --cpf ... --email ... --telefone ...`.
7. Inicie o servidor:

   ```powershell
   python manage.py runserver
   ```

8. Acesse:
   - morador: <http://127.0.0.1:8000/entrar/> — `mariana.souza@email.com` / `senha1234`;
   - Central: <http://127.0.0.1:8000/central/entrar/> — `rodrigo.silva@central.com` / `senha1234`.

No Linux e no macOS os comandos são os mesmos. Para ativar o ambiente, use `source .venv/bin/activate`, e para copiar o arquivo, `cp`.

## Testes

```powershell
python manage.py test
```

São 115 testes, entre eles:

- testes de arquitetura, que conferem se as views herdam de `View` e se os services ficam sem HTTP;
- testes das regras de cada RF;
- testes dos gatilhos do banco.

A conta do `.env` precisa ter a permissão `CREATEDB`, que a `riscos_admin` já tem.

## Comandos de manutenção

| Comando | Para quê |
|---|---|
| `python manage.py aplicar_retencao` | Aplica os prazos do RNF007 (3 meses, 5 anos, 1 semana e 6 meses). Agende uma vez por dia |
| `python manage.py geocodificar_residencias` | Busca no Nominatim as coordenadas das residências que ainda não têm, com 1 consulta por segundo |

## Documentação

| Caminho | Conteúdo |
|---|---|
| [`docs/prd/0001-riscos-de-bairro.md`](docs/prd/0001-riscos-de-bairro.md) | Requisitos do produto (PRD) |
| [`docs/arquitetura.md`](docs/arquitetura.md) | Camadas, regras de cada uma e controle de acesso |
| [`docs/adr/`](docs/adr) | Decisões de arquitetura |
| [`docs/specs/`](docs/specs) | Especificação de cada funcionalidade, com os testes |
| [`docs/poo.md`](docs/poo.md) | Onde estão a abstração, o encapsulamento, a herança e o polimorfismo |
| [`docs/state.md`](docs/state.md) | Pendências e próximos passos |
| [`banco/README.md`](banco/README.md) | Introdução e script SQL para a disciplina de Banco de Dados |
| [`.agents/skills/`](.agents/skills) | Skills usadas no desenvolvimento (boas práticas de Python e Django, OWASP, PRD, spec e ADR) |

## Estrutura

```text
core/          configurações, mixins de acesso, domínio comum, migração dos objetos SQL
contas/        usuário, cadastro, acesso, minha conta, gestão de usuários
ocorrencias/   registro, consulta, análise, status, histórico, denúncias, mapa, retenção
notificacoes/  notificações de status e alertas
auditoria/     eventos de segurança
banco/         script SQL (DDL, gatilhos, índices, visões, contas e permissões)
templates/     layouts do morador (celular) e da Central (computador)
static/        CSS, JavaScript e Leaflet
```

Cada app segue o padrão do projeto-base: `models/`, `dominio/`, `forms/`, `services/`, `views/`, `templates/` e `tests/`.
