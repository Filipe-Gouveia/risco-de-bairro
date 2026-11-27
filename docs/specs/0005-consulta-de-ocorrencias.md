# Spec 0005: Consulta de ocorrências

- **Status:** Implementado
- **Requisitos:** RF005, RF006, RF007, RF012, RS005 e RS006
- **Depende de:** [Spec 0004](0004-registro-de-ocorrencias.md)

## `ConsultaOcorrenciaService`

| Método | Regra |
|---|---|
| `listar_do_morador(morador, filtros, pagina)` | Só as ocorrências do próprio morador, da mais recente para a mais antiga |
| `obter_do_morador(codigo, morador)` | A ocorrência de outro morador levanta `OcorrenciaNaoEncontrada`, e a tentativa vai para a auditoria (RS005 ⁴) |
| `historico_para_morador(ocorrencia)` | Só os registros de status, com a observação pública. Sem análise interna (RF005 ³) |
| `listar_para_central(filtros, pagina)` | Todas as ocorrências, com `select_related("morador", "analise")` |
| `obter_para_central(codigo)` | Detalhe completo, com morador, análise, denúncia e histórico |
| `obter_evidencia(codigo, evidencia, usuario)` | Aplica a mesma verificação de dono, ou exige a Central |

`FiltrosOcorrencia` reúne os filtros, que podem ser combinados:

- protocolo;
- tipo;
- status;
- risco, incluindo “Não classificada”;
- período inicial e final;
- localização, por rua ou bairro.

## `HistoricoService.listar(filtros, pagina)`

Lê a visão `vw_historico_ocorrencias`, pelo model `ResumoHistorico`, que é somente leitura. A visão mostra:

- o risco e o status;
- o resultado do acompanhamento, que é a última observação pública de status;
- a última alteração e quem a fez.

Depois de 3 meses, aparece só o registro resumido.

## Rotas

| Rota | Nome | View | Acesso |
|---|---|---|---|
| `/inicio/` | `inicio` | `InicioView` | Morador |
| `/ocorrencias/` | `minhas` | `MinhasOcorrenciasView` | Morador |
| `/ocorrencias/<uuid>/` | `detalhe` | `OcorrenciaDetailView` | Dono |
| `/ocorrencias/<uuid>/evidencias/<uuid>/` | `evidencia` | `EvidenciaView` | Dono ou Central |
| `/central/ocorrencias/` | `central_lista` | `CentralOcorrenciasView` | Central |
| `/central/ocorrencias/<uuid>/` | `central_detalhe` | `CentralOcorrenciaDetailView` | Central |
| `/central/historico/` | `historico` | `HistoricoView` | Central |

O botão “Voltar” do detalhe da Central usa `?origem=` (`lista`, `historico`, `mapa` ou `denuncias`) para voltar à lista de origem (RF005).

Textos livres são exibidos com o escape automático e `linebreaksbr`, sem `safe` (RS006 ²).

## Testes

- [x] O morador vê só as próprias ocorrências.
- [x] Outro morador recebe 404, sem dados, e a tentativa é auditada.
- [x] A evidência de outro morador é negada.
- [x] Um texto com `<script>` aparece escapado.
- [x] A Central vê os dados do morador.
- [x] Os filtros combinados funcionam, incluindo “Não classificada”.
- [x] A pesquisa sem resultado mostra a mensagem.
- [x] A lista da Central não faz uma consulta extra por linha (`assertNumQueries`).
- [x] A visão do histórico devolve o protocolo, o morador, o status e “Sistema” como responsável.
