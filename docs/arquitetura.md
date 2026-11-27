# Arquitetura

O projeto segue MVT, com as regras de negócio concentradas na camada de service. O motivo dessa decisão está na [ADR 0001](adr/0001-mvt-com-camada-de-service.md).

## Apps

| App | Responsabilidade | Requisitos |
|---|---|---|
| `core` | Configurações, mixins de acesso por perfil, exceção base, classes de domínio compartilhadas (coordenada, arquivos, datas), migração dos objetos SQL | RNF001, RS006, RS007 |
| `contas` | Usuário, cadastro, acesso, “Minha conta” e gestão de usuários | RF001, RF002, RF003, RF011 |
| `ocorrencias` | Registro, consulta, análise, status, histórico, denúncias falsas, mapa e retenção | RF004 a RF008, RF010, RF012 a RF014 |
| `notificacoes` | Notificações de status e alertas de risco | RF009 |
| `auditoria` | Registro dos eventos de segurança | RNF004 |

## Fluxo de uma requisição

```mermaid
flowchart LR
    Requisicao([Requisição]) --> URL
    URL --> View
    View -->|valida a entrada| Form
    View -->|chama| Service
    Service --> Model[Model / ORM]
    View -->|renderiza| Template
    View -->|redireciona| Redirect[Redirect]
    Template --> Resposta([Resposta])
    Redirect --> Resposta
```

## Views (`<app>/views/`)

- Toda view é uma classe que herda diretamente de `django.views.View`.
- Implemente apenas os métodos HTTP necessários (`get`, `post`).
- Mixins de controle de acesso, como `LoginRequiredMixin`, são permitidos.
- Não use views baseadas em função nem generic views (`ListView`, `CreateView` etc.).
- A view só recebe a requisição, chama o service e retorna a resposta (template ou redirect).
- A view não contém regra de negócio nem acessa o ORM diretamente. Por isso, não usa `get_object_or_404`.
- `login()` e `logout()` são chamados na view, pois alteram a sessão HTTP e precisam de `request` ([ADR 0002](adr/0002-modelo-de-usuario-customizado.md)).

## Forms (`<app>/forms/`)

- Validam o formato da entrada e renderizam os campos.
- A gravação é feita pelo service, sem `form.save()`.

## Services (`<app>/services/`)

- Toda regra de negócio fica aqui, incluindo validações de negócio e consultas ao ORM.
- Services não recebem `request` nem retornam `HttpResponse`.
- Falhas são comunicadas por exceções de domínio (`<app>/exceptions.py`), que a view converte em respostas HTTP.

## Domínio (`<app>/dominio/`)

- Classes Python puras, sem ORM e sem HTTP, que representam conceitos do negócio: `Cpf`, `Coordenada`, `PoliticaDeSenha`, `LimiteDeTentativas`, os estados da ocorrência, os tipos de arquivo e a grade do mapa de calor.
- Os services usam essas classes para aplicar as regras. Elas podem ser testadas sem banco de dados ([ADR 0004](adr/0004-camada-de-dominio-orientada-a-objetos.md)).
- O mapa dos pilares da orientação a objetos está em [`docs/poo.md`](poo.md).

## Models (`<app>/models/`)

- Definem campos, relacionamentos e metadados, sem regra de negócio.
- As invariantes simples ficam em `CheckConstraint` e `UniqueConstraint`. As que dependem de outras linhas ou da data atual ficam nos gatilhos de `banco/02_gatilhos.sql` ([ADR 0003](adr/0003-postgresql-com-objetos-sql-versionados.md)).

## Controle de acesso

- `core/mixins.py` define `MoradorRequeridoMixin` e `CentralRequeridoMixin`. Os dois herdam de `PerfilRequeridoMixin`, que herda de `LoginRequiredMixin`.
- Um perfil errado recebe 403, e o acesso negado é registrado na auditoria (RNF001 e RNF004).
- O service filtra pelo dono do registro e levanta uma exceção de domínio: o morador recebe 404 para a ocorrência de outra pessoa (RS005).
- Os endereços usam o `codigo` (UUID) e nunca o id sequencial.

## Templates

- Cuidam apenas da apresentação, sem lógica de negócio.

## Admin

- O Django Admin não é usado: o sistema não tem perfil de administrador. As contas da Central são criadas pela tela “Novo usuário da Central” (RF011), e a primeira conta, pelo comando `criar_central_inicial` ([ADR 0002](adr/0002-modelo-de-usuario-customizado.md)).

## Banco de dados

- O PostgreSQL é obrigatório. O SQL entregue na disciplina de Banco de Dados fica em `banco/`.
- A migração `core/0001_objetos_do_banco` executa os mesmos arquivos de gatilhos, índices e visões.
- A visão `vw_historico_ocorrencias` é lida pelo model `ResumoHistorico` (`managed = False`).

## Exemplos

Leitura:

```python
class MinhasOcorrenciasView(MoradorRequeridoMixin, View):
    def get(self, request):
        filtro = FiltroOcorrenciasForm(request.GET, campos=CAMPOS_FILTRO_MORADOR)
        pagina = ConsultaOcorrenciaService.listar_do_morador(request.user, FiltrosOcorrencia.de(filtro.filtros()))
        return render(request, "ocorrencias/morador/lista.html", {"filtro": filtro, "pagina": pagina})
```

Alteração, com a exceção de domínio convertida em resposta HTTP:

```python
class OcorrenciaDetailView(MoradorRequeridoMixin, View):
    def get(self, request, codigo):
        try:
            ocorrencia = ConsultaOcorrenciaService.obter_do_morador(codigo, request.user)
        except OcorrenciaNaoEncontrada as exc:
            raise Http404 from exc
        ...
```

Erro de regra mostrado no campo do formulário:

```python
try:
    AnaliseService.salvar(codigo, responsavel=request.user, **form.cleaned_data)
except ErroDeDominio as erro:
    mostrar_erro_no_form(form, erro)   # usa erro.campo para marcar o campo certo
    return self._render(request, ocorrencia, form)
```
