# Spec 0010: Objetos do banco de dados

- **Status:** Implementado
- **Requisitos:** RNF009, RS011 e os itens da disciplina de Banco de Dados
- **Decisões:** [ADR 0003](../adr/0003-postgresql-com-objetos-sql-versionados.md)

## Arquivos (`banco/`)

| Arquivo | Conteúdo |
|---|---|
| `00_criar_banco.sql` | Conta `riscos_admin` e banco `riscos_bairro` |
| `01_estrutura.sql` | 11 tabelas com integridade de entidade, referencial, de domínio e definida pelo usuário |
| `02_gatilhos.sql` | 8 gatilhos (veja a lista abaixo) |
| `03_indices.sql` | 7 índices: composto, parcial e de expressão |
| `04_visoes.sql` | `vw_historico_ocorrencias` (usada no RF012) e `vw_resumo_ocorrencias_por_bairro` |
| `05_usuarios_e_permissoes.sql` | Grupos `grp_aplicacao` e `grp_consulta`, contas `riscos_app` e `riscos_relatorio`, com `GRANT` e `REVOKE` |
| `06_dados_e_testes.sql` | Dados fictícios e comandos que devem falhar |
| `script_completo.sql` | União dos arquivos 01 a 05 |

Os 8 gatilhos de `02_gatilhos.sql`:

- protocolo sequencial;
- ocorrência protegida;
- limite de 5 evidências;
- histórico imutável;
- denúncia protegida;
- usuário protegido, com idade mínima e última conta ativa da Central;
- histórico de conta imutável;
- auditoria imutável.

A migração `core/0001_objetos_do_banco` executa os arquivos 02, 03 e 04 no banco do sistema.

## Testes

- [x] O histórico não pode ser alterado nem excluído.
- [x] Os dados enviados pelo morador não mudam, e o encerramento sem análise é recusado.
- [x] Uma conta não pode ser excluída, o perfil não muda e a última conta ativa da Central não é inativada.
- [x] A sexta evidência é recusada, e o tamanho é verificado por categoria.
- [x] A visão do histórico e os índices existem.
