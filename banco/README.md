# Banco de dados – Sistema de Gerenciamento de Riscos de Bairro

**Centro Universitário CESMAC · Sistemas de Informação · 4º período, Turma A**
**Equipe:** Filipe Castelo Branco Gouveia e Oton Camilo de Moura Vasco Farias
**SGBD:** PostgreSQL 16

## Introdução

O sistema liga os moradores de um bairro ou condomínio à Central de Segurança. O morador se cadastra e registra ocorrências: furto, roubo, situação suspeita e outros tipos. Ele indica o local no mapa e pode enviar fotos, vídeos ou PDFs. A ocorrência recebe um protocolo sequencial, como `OC-2026-000148`.

A Central de Segurança faz o atendimento:

- analisa a ocorrência e classifica o risco (baixo, médio ou alto);
- atualiza o status: Registrada → Em análise → Em atendimento → Encerrada;
- avisa por alerta os moradores que moram a até 500 m do local;
- registra as possíveis denúncias falsas;
- gerencia as contas.

O banco guarda essas informações e protege as regras mais importantes no próprio PostgreSQL. Assim, uma regra continua valendo mesmo que alguém acesse o banco por fora do sistema:

- o histórico não pode ser apagado;
- a ocorrência não é encerrada sem análise;
- a última conta da Central não pode ser inativada.

### Tabelas

| Tabela | Guarda |
|---|---|
| `usuario` | Contas de Morador e da Central de Segurança |
| `historico_conta` | Alterações feitas nas contas: quem fez, valor anterior e valor novo |
| `tentativa_acesso` | Tentativas de acesso, usadas para bloquear o acesso após 5 erros em 15 minutos |
| `registro_auditoria` | Eventos de segurança, guardados por 6 meses |
| `ocorrencia` | Ocorrências registradas pelos moradores |
| `evidencia` | Arquivos enviados com a ocorrência, até 5 por ocorrência |
| `analise_ocorrencia` | Classificação de risco e observações internas da Central |
| `historico_ocorrencia` | Mudanças de status, de análise e de denúncia |
| `denuncia_falsa` | Análise de possível denúncia falsa |
| `alerta` | Alertas emitidos pela Central |
| `notificacao` | Central de notificações do morador |

## Onde está cada item pedido

| Item (1 ponto cada) | Arquivo | O que foi feito |
|---|---|---|
| Tabelas (DDL) com as 4 integridades | `01_estrutura.sql` | Veja os detalhes logo abaixo da tabela |
| Trigger | `02_gatilhos.sql` | Veja os detalhes logo abaixo da tabela |
| Campo indexado | `03_indices.sql` | Veja os detalhes logo abaixo da tabela |
| Contas e permissões | `05_usuarios_e_permissoes.sql` | Veja os detalhes logo abaixo da tabela |
| View | `04_visoes.sql` | Veja os detalhes logo abaixo da tabela |

**Tabelas com as 4 integridades.** As 11 tabelas estão em `01_estrutura.sql`. Cada restrição tem um comentário que indica o tipo de integridade:

- **[E] Entidade:** chave primária em todas as tabelas.
- **[R] Referencial:** 18 chaves estrangeiras, com `ON DELETE RESTRICT` ou `CASCADE`.
- **[D] Domínio:** `NOT NULL`, tamanhos e `CHECK` com os valores permitidos.
- **[U] Definida pelo usuário:** `CHECK` com regras de negócio. Exemplos:
  - descrição de até 1.000 caracteres;
  - vídeo de até 45 MB e imagem de até 15 MB;
  - morador com o cadastro completo;
  - justificativa obrigatória para concluir uma análise de denúncia.

**Trigger.** São 8 gatilhos em `02_gatilhos.sql`:

- protocolo sequencial;
- limite de 5 evidências;
- encerrar só depois da análise;
- dados do morador que não mudam depois do envio;
- histórico que não pode ser alterado nem excluído;
- conta que nunca é excluída;
- idade mínima de 18 anos;
- última conta da Central que não pode ser inativada.

**Campo indexado.** Há 7 índices em `03_indices.sql`:

- `ix_ocorrencia_status_registro` é composto e usado na lista da Central;
- `ix_ocorrencia_coordenadas` é um índice parcial;
- `ix_usuario_bairro` é um índice de expressão sobre `upper(bairro)`.

**Contas e permissões.** Em `05_usuarios_e_permissoes.sql`:

- grupos `grp_aplicacao` e `grp_consulta`;
- contas `riscos_app`, usada pelo sistema, e `riscos_relatorio`, só para leitura;
- `GRANT` e `REVOKE` seguindo o menor privilégio:
  - o sistema não pode excluir contas nem alterar históricos;
  - a conta de relatórios só lê uma visão sem dados pessoais.

**View.** Em `04_visoes.sql`:

- `vw_historico_ocorrencias` é usada pela tela de histórico do sistema;
- `vw_resumo_ocorrencias_por_bairro` traz totais por bairro, tipo e mês, sem dados pessoais.

## Como executar no DBeaver

O DBeaver é o programa usado para abrir o banco; o banco em si é o servidor PostgreSQL instalado no computador (no Windows ele roda como o serviço `postgresql-x64-NN`). Os scripts funcionam no PostgreSQL 13 ou mais recente; para ver a versão, rode `SELECT version();` no DBeaver.

**Atalhos importantes do DBeaver**
- **Alt+X** (*Executar script*): roda o arquivo inteiro, comando por comando. Use sempre este para os arquivos desta pasta.
- Ctrl+Enter roda só o comando onde está o cursor, e por isso não serve para os scripts.
- O banco usado pelo editor aparece na barra de cima do editor SQL (*Active datasource / catalog*). Confira antes de apertar Alt+X.
- Deixe o **Auto-commit** ligado (ícone na barra de ferramentas). É o padrão.

### Caminho 1 – banco do sistema (para rodar a aplicação)

1. No DBeaver, use a conexão do usuário **postgres** (`localhost`, porta `5432`, senha definida na instalação do PostgreSQL).
2. Abra `00_criar_banco.sql` (*Arquivo > Abrir arquivo*), escolha essa conexão e aperte **Alt+X**. São criados a conta `riscos_admin` e o banco `riscos_bairro`.
3. Atualize a conexão (F5). Se o banco `riscos_bairro` não aparecer, edite a conexão e marque *PostgreSQL > Mostrar todos os bancos (Show all databases)*.
4. No terminal, dentro da pasta do projeto, crie as tabelas, gatilhos, índices e visões:
   ```powershell
   python manage.py migrate
   python manage.py popular_dados_ficticios
   ```
5. De volta ao DBeaver, abra `05_usuarios_e_permissoes.sql` com o banco `riscos_bairro` selecionado e aperte **Alt+X**.
6. Para ver o resultado: *riscos_bairro > Esquemas > public*:
   - **Tabelas**: os gatilhos de cada uma ficam em *Triggers*;
   - **Visões (Views)**;
   - **Funções**: as funções dos gatilhos.

### Caminho 2 – somente o script SQL (para mostrar ao professor)

1. Crie um banco vazio: clique com o botão direito em *Bancos de dados > Criar novo banco de dados*, por exemplo `riscos_bairro_sql`.
2. Com esse banco selecionado, abra `script_completo.sql` (une os arquivos 01 a 05) e aperte **Alt+X**.
3. Opcional: abra `06_dados_e_testes.sql` e aperte **Alt+X**. Ele insere dados fictícios e mostra o protocolo gerado pelo gatilho.

Os comandos de teste comentados no fim do `06` **devem falhar**, um para cada regra (encerrar sem análise, apagar conta, alterar o histórico, CPF repetido...). Para conferir, selecione uma linha sem o `--` e aperte Ctrl+Enter: o DBeaver mostra a mensagem de erro do PostgreSQL.

O arquivo 05 pode ser executado mais de uma vez e em mais de um banco: as contas só são criadas se ainda não existirem, porque elas valem para o servidor inteiro.

### Pelo terminal (psql), se preferir

```bash
psql -U postgres -f banco/00_criar_banco.sql
psql -U postgres -d riscos_bairro_sql -f banco/script_completo.sql
```

## Relação com o sistema (Django)

No sistema, as tabelas são criadas pelas migrações do Django com o comando `python manage.py migrate`. As migrações têm os mesmos nomes de tabelas, colunas e restrições do `01_estrutura.sql`.

Os arquivos `02_gatilhos.sql`, `03_indices.sql` e `04_visoes.sql` são lidos e executados pela migração `core/migrations/0001_objetos_do_banco.py`. Por isso, os gatilhos e as visões entregues aqui são os mesmos usados pela aplicação.

A tela de histórico (RF012) lê a visão `vw_historico_ocorrencias` pelo model `ResumoHistorico`, que é somente leitura (`managed = False`).

As senhas que aparecem nos scripts são exemplos para o ambiente de desenvolvimento. Em produção, elas devem ser trocadas e guardadas fora do código, no arquivo `.env` (RS011).
