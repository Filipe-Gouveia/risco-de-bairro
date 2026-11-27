# Spec 0007: Notificações e alertas

- **Status:** Implementado
- **Requisitos:** RF009, RNF008 e RS008
- **Depende de:** [Spec 0006](0006-atendimento-pela-central.md)

## Modelos

- **`Alerta`** (`alerta`):
  - ocorrência e quem emitiu;
  - mensagem com até 280 caracteres;
  - risco copiado da análise;
  - `criterio` (RAIO ou BAIRRO);
  - `logradouro`, só a rua;
  - total de destinatários.
- **`Notificacao`** (`notificacao`):
  - destinatário e tipo (STATUS ou ALERTA);
  - ocorrência e alerta;
  - mensagem;
  - `status_novo`;
  - `lida` e `lida_em`. O `CHECK` garante que os dois sejam coerentes.

## Destinatários (padrão Strategy)

| Critério | Quando | Regra |
|---|---|---|
| `CriterioPorRaio` | A ocorrência tem coordenadas | Moradores ativos com residência a até 500 m. Primeiro filtra por um retângulo no banco, depois calcula a distância exata com Haversine |
| `CriterioPorBairro` | A ocorrência não tem coordenadas | Moradores ativos do mesmo bairro, sem diferenciar maiúsculas |

As coordenadas das residências vêm do Nominatim e nunca saem do servidor. As residências ainda sem coordenadas são buscadas de novo pelo comando `geocodificar_residencias`.

## Services

| Método | Regra |
|---|---|
| `NotificacaoService.notificar_status(ocorrencia, status)` | Texto: “A ocorrência OC-… foi atualizada para …”, sem observações internas |
| `NotificacaoService.listar / contar_nao_lidas / marcar_como_lida / marcar_todas_como_lidas` | Sempre filtrados pelo destinatário (RS005 ³) |
| `AlertaService.emitir(codigo, mensagem, responsavel)` | Exige a ocorrência classificada (RF009 ³). A `MensagemDeAlerta` recusa o texto vazio, acima de 280 caracteres, com o nome do autor, com telefone ou CPF, ou com o número da casa |
| `AlertaService.previa(codigo)` | Mostra o critério e a quantidade de destinatários antes do envio |
| `AlertaService.envios_recentes()` | Alertas e notificações automáticas, com a contagem de lidas |

Notificações e alertas não têm edição: para corrigir, a Central emite um novo alerta.

## Rotas

| Rota | Nome | View | Acesso |
|---|---|---|---|
| `/notificacoes/` | `lista` | `NotificacoesView` (`?filtro=nao_lidas`) | Morador |
| `/notificacoes/<uuid>/lida/` | `marcar_lida` | `MarcarLidaView` (POST) | Destinatário |
| `/notificacoes/marcar-todas/` | `marcar_todas` | `MarcarTodasView` (POST) | Morador |
| `/central/alertas/` | `alertas` | `AlertasView` | Central |

## Testes

- [x] O alerta vai só para as residências a até 500 m.
- [x] Sem coordenadas, o alerta vai para o bairro.
- [x] A mensagem com o nome do autor, com o número da casa ou acima de 280 caracteres é recusada.
- [x] O alerta exige a ocorrência classificada.
- [x] A tela mostra a prévia da quantidade de destinatários.
- [x] A notificação de status é marcada como lida e abre a ocorrência.
- [x] Ninguém marca a notificação de outra pessoa.
- [x] A aba “Não lidas” mostra o total.
