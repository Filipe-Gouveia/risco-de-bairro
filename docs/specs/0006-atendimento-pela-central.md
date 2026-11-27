# Spec 0006: Atendimento pela Central

- **Status:** Implementado
- **Requisitos:** RF008, RF010, RF013 e RNF009
- **Decisões:** [ADR 0004](../adr/0004-camada-de-dominio-orientada-a-objetos.md)
- **Depende de:** [Spec 0005](0005-consulta-de-ocorrencias.md)

## Modelos

- **`Analise`** (`analise_ocorrencia`, 1:1 com a ocorrência):
  - `risco`;
  - `observacoes`, com até 2.000 caracteres e de uso interno;
  - `verificacao_adicional`, que começa como “Não”;
  - `responsavel`;
  - `analisada_em`.
- **`RegistroHistorico`** (`historico_ocorrencia`):
  - `tipo` (REGISTRO, STATUS, ANALISE ou DENUNCIA);
  - `campo`, `valor_anterior` e `valor_novo`;
  - `observacao`, que é pública;
  - `justificativa`;
  - `responsavel`.

  O banco não deixa alterar nem excluir esses registros fora da retenção.
- **`DenunciaFalsa`** (`denuncia_falsa`, 1:1 com a ocorrência):
  - `motivo`, com até 1.000 caracteres;
  - `situacao`;
  - `justificativa`, com até 2.000 caracteres e obrigatória para concluir (`CHECK`);
  - quem registrou e o responsável;
  - as datas.

## Domínio: estados da ocorrência (padrão State)

`Registrada`, `EmAnalise`, `EmAtendimento` e `Encerrada` herdam de `EstadoDaOcorrencia`. O `FluxoDeStatus.validar(atual, novo, justificativa, analise_concluida)` aplica estas regras:

- o novo status precisa ser diferente do atual;
- entrar em “Encerrada” exige a análise. Essa regra é perguntada ao próprio estado, com `exige_analise_para_entrar()`;
- voltar a um status anterior exige justificativa.

## Services

| Método | Regra |
|---|---|
| `AnaliseService.salvar(codigo, responsavel, risco, observacoes, verificacao_adicional)` | O risco é obrigatório. Não pode ser alterada depois de “Encerrada”. Cada mudança vai para o histórico com o valor anterior |
| `StatusService().atualizar(codigo, responsavel, novo_status, observacao, justificativa)` | Usa o `FluxoDeStatus`. A observação tem até 500 caracteres. Grava o histórico e notifica o morador na mesma transação |
| `DenunciaService.salvar(codigo, responsavel, motivo, situacao, justificativa)` | O motivo é obrigatório para iniciar e não muda depois. A justificativa é obrigatória para concluir. Depois de concluída, nada muda. Não existe exclusão nem penalidade |

## Rotas (acesso: Central)

| Rota | Nome | View |
|---|---|---|
| `/central/ocorrencias/<uuid>/analise/` | `analise` | `AnaliseView` |
| `/central/ocorrencias/<uuid>/status/` | `status` | `StatusView` |
| `/central/denuncias/` | `denuncias` | `DenunciasView` (lista e formulário da selecionada) |
| `/central/ocorrencias/<uuid>/denuncia/` | `denuncia_salvar` | `DenunciaSalvarView` (POST) |

Na tela de status, o campo de justificativa aparece quando o status escolhido é anterior ao atual.

## Testes

- [x] O fluxo de status segue as regras do RF010.
- [x] A mudança de status notifica o morador e grava o histórico com os valores anterior e novo.
- [x] O encerramento sem análise é bloqueado no service e no banco.
- [x] A observação acima de 500 caracteres é recusada.
- [x] A análise exige o risco e grava o valor anterior.
- [x] A análise não muda depois de “Encerrada”.
- [x] O morador não vê as observações internas.
- [x] A denúncia exige o motivo e a justificativa para concluir e trava depois de concluída.
- [x] A denúncia não bloqueia a conta.
- [x] O retorno de status pela tela exige justificativa.
