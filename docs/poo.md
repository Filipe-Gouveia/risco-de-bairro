# Orientação a objetos no projeto

Este documento mostra onde cada pilar da orientação a objetos aparece no código. Ele serve de roteiro para a apresentação.

## 1. Abstração

Classes abstratas (`ABC`) definem **o que** um objeto faz, sem dizer **como**:

| Classe abstrata | Arquivo | Contrato |
|---|---|---|
| `TipoDeArquivo` | `core/dominio/arquivos.py` | `reconhece(cabecalho)` e `limpar(conteudo)` |
| `EstadoDaOcorrencia` | `ocorrencias/dominio/status.py` | `exige_analise_para_entrar()`, `permite_revisar_analise()`, `eh_retorno_para()` |
| `CriterioDeDestinatarios` | `notificacoes/services/destinatarios.py` | `selecionar(ocorrencia)` |
| `PerfilDeAcesso` | `contas/dominio/perfis.py` | `rota_inicial` e `layout` |
| `Geocodificador` | `contas/dominio/geocodificacao.py` | `buscar(endereco)` |

Os services também são abstrações. A view chama `StatusService().atualizar(...)` sem saber das tabelas, do histórico nem da notificação envolvidos.

## 2. Encapsulamento

- **`Cpf` e `Telefone`** (`contas/dominio/documentos.py`):
  - guardam os dígitos em atributo privado (`self.__digitos`);
  - só deixam ler pelas propriedades `digitos`, `formatado` e `mascarado`;
  - não existe `Cpf` inválido, porque a validação acontece no construtor.
- **`Coordenada`** (`core/dominio/coordenada.py`):
  - é imutável (`@dataclass(frozen=True)`);
  - valida latitude e longitude ao ser criada;
  - oferece `distancia_metros()` e `caixa_ao_redor()`.
- **`TipoDeArquivo`** guarda o limite em `self._tamanho_maximo` e o expõe pela propriedade `tamanho_maximo`.
- **`NominatimGeocodificador`** esconde a trava, o intervalo de 1 segundo e o cache (`_trava`, `_ultima_requisicao`, `_cache`), que são detalhes da política de uso do serviço.
- **`LimiteDeTentativas`** concentra a regra “5 falhas em 15 minutos, bloqueio de 15 minutos”. O `TentativasService` só fornece os horários.

## 3. Herança

- **Arquivos:**

  ```
  TipoDeArquivo
  ├── Imagem ── ImagemJpeg, ImagemPng
  ├── DocumentoPdf
  └── VideoMp4
  ```

- **Status da ocorrência:**

  ```
  EstadoDaOcorrencia
  ├── Registrada
  ├── EmAnalise
  ├── EmAtendimento
  └── Encerrada
  ```

- **Mixins de acesso:**

  ```
  LoginRequiredMixin
  └── PerfilRequeridoMixin
      ├── MoradorRequeridoMixin
      └── CentralRequeridoMixin
  ```

- **Exceções:**

  ```
  ErroDeDominio
  ├── RecursoNaoEncontrado ── OcorrenciaNaoEncontrada, UsuarioNaoEncontrado, …
  ├── ArquivoInvalido
  ├── TransicaoInvalida
  └── …
  ```

- **Views:**
  - `EntrarCentralView` herda de `EntrarView` e só troca o template;
  - todas as views herdam de `django.views.View`.
- **Models:** `Usuario` herda de `AbstractBaseUser`.
- **Forms:** os mixins `CamposDeIdentificacaoMixin` e `CamposDeEnderecoMixin` são reaproveitados pelo cadastro, pela conta e pela gestão de usuários.

## 4. Polimorfismo

- **`ValidadorDeArquivos.validar()`:**
  - percorre uma lista de `TipoDeArquivo` e chama `reconhece()` e `limpar()` sem saber o formato;
  - a `Imagem` grava de novo sem EXIF;
  - o `VideoMp4` apaga as caixas `udta` e `meta`;
  - o `DocumentoPdf` mantém o conteúdo.
- **`FluxoDeStatus.validar()`:** pergunta ao estado de destino `exige_analise_para_entrar()`. Só `Encerrada` responde `True`, e não há `if status == "ENCERRADA"`.
- **`AlertaService.emitir()`:** chama `criterio_para(ocorrencia).selecionar(ocorrencia)`, que pode ser `CriterioPorRaio` (500 m) ou `CriterioPorBairro`, quando não há coordenadas.
- **`perfil_de(usuario).rota_inicial`:** leva o Morador ao início e a Central à lista de ocorrências, sem `if perfil == ...` nas views.
- **`geocodificador_configurado()`:** devolve `NominatimGeocodificador`, `GeocodificadorDesativado` ou `GeocodificadorFalso`, conforme a configuração. O `GeocodificacaoService` usa qualquer um deles.
- **Exceções:** a view captura `ErroDeDominio`, e cada subclasse traz a própria mensagem e o campo (`erro.campo`) que vai ser marcado no formulário.

## Padrões de projeto usados

- **State:** status da ocorrência (`ocorrencias/dominio/status.py`).
- **Strategy:** destinatários do alerta (`notificacoes/services/destinatarios.py`).
- **Injeção de dependência:**
  - `StatusService(fluxo=...)`;
  - `GeocodificacaoService(geocodificador=...)`;
  - `MapaService(grade=...)`;
  - `RetencaoService(politica=...)`.
- **Value Object:** `Cpf`, `Telefone`, `Coordenada` e `ArquivoValidado`.
