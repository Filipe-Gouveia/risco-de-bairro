# Spec 0004: Registro de ocorrências

- **Status:** Implementado
- **Requisitos:** RF004, RNF009, RNF016 e RS007
- **Depende de:** [Spec 0002](0002-contas-e-acesso.md)

## Modelos

### `Ocorrencia` (`ocorrencia`)

| Campo | Regras |
|---|---|
| `codigo` | UUID usado nos endereços |
| `protocolo` | `OC-AAAA-000000`, gerado pelo gatilho `trg_ocorrencia_protocolo` (sequência no banco) |
| `morador` | `PROTECT` |
| `tipo` | Furto, Roubo, Violência, Acidente, Pessoa desaparecida, Incêndio, Situação suspeita ou Outros |
| `descricao` | Até 1.000 caracteres e não pode ser só espaços. Vira `NULL` só na retenção |
| `status` | Começa como `REGISTRADA` |
| `origem_local` | `RESIDENCIA`, `DISPOSITIVO`, `MAPA` ou `OUTRO` |
| `logradouro`, `numero`, `bairro`, `ponto_referencia` | Endereço em texto |
| `latitude`, `longitude` | Opcionais (mapa fora do ar) e sempre preenchidas em par |
| `registrada_em`, `status_atualizado_em`, `dados_eliminados_em` | Datas controladas pelo sistema |

### `Evidencia` (`evidencia`)

- Arquivo com nome gerado pelo sistema.
- Categoria `IMAGEM`, `PDF` ou `VIDEO`.
- `CHECK` de 15 MB, ou 45 MB para vídeo.
- Gatilho que limita a 5 evidências por ocorrência.

## `RegistroOcorrenciaService.registrar(morador, dados, arquivos)`

1. Valida o tipo, a descrição, a origem e a quantidade de arquivos.
2. Define o endereço em texto:
   - `RESIDENCIA` usa o endereço da conta, ignorando o formulário;
   - `DISPOSITIVO` e `MAPA` exigem logradouro e bairro;
   - `OUTRO` exige também o ponto de referência (RF004 ²).
3. Define as coordenadas: sem coordenadas no formulário, `RESIDENCIA` usa as da residência. As outras origens ficam só com o texto (RF004 ¹⁰).
4. Valida e limpa cada arquivo com `validador_de_evidencia()`, antes da transação.
5. Em uma única transação, grava a ocorrência, as evidências e o histórico “Registrada” (responsável: sistema). Se algo falhar, nada é gravado e os arquivos são apagados (RNF009).

## Rotas (acesso: Morador)

| Rota | Nome | View |
|---|---|---|
| `/ocorrencias/nova/` | `registrar` | `OcorrenciaCreateView` |
| `/ocorrencias/<uuid>/enviada/` | `enviada` | `OcorrenciaEnviadaView` (protocolo, tipo, data e status) |

## Tela

O `static/js/registrar.js` cuida do mapa e dos arquivos:

- o mapa Leaflet abre com o marcador na residência do titular, a única tela que recebe essas coordenadas;
- “Usar minha localização” só é usado com a permissão do aparelho (RNF005);
- “Informar outro local” mostra os campos de endereço em texto;
- a lista de arquivos permite remover cada um antes do envio, até 5;
- antes do botão de envio aparece o aviso dos números 190, 192 e 193 (RF004 ⁷).

## Testes

- [x] O protocolo é sequencial, o status inicial é “Registrada” e o histórico registra o sistema como responsável.
- [x] A origem “residência” usa o endereço do cadastro, e não o do formulário.
- [x] “Outro local” exige o ponto de referência.
- [x] Sem mapa, a ocorrência é registrada só com o texto.
- [x] A descrição só com espaços e mais de 5 evidências são recusadas.
- [x] Uma evidência inválida não deixa registro parcial.
- [x] A tela de envio mostra o protocolo, e o aviso de emergência aparece antes do envio.
