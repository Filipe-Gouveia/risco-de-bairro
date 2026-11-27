# ADR 0003: PostgreSQL com gatilhos, índices e visões versionados em SQL

- **Status:** Aceito
- **Data:** 2026-11-24

## Contexto

O projeto também é avaliado na disciplina de Banco de Dados, que pede:

- tabelas com as quatro integridades;
- gatilho;
- campo indexado;
- contas com permissões;
- visão.

Algumas regras do Documento de Requisitos precisam valer mesmo fora da aplicação (RS011):

- o histórico não pode ser alterado;
- as contas não podem ser excluídas;
- o protocolo deve ser sequencial;
- a ocorrência só é encerrada depois da análise.

O SQLite do projeto-base não tem gatilhos em PL/pgSQL nem contas de acesso.

## Decisão

- O banco é o PostgreSQL 16, configurado pelas variáveis `DB_*` do `.env`.
- As tabelas são criadas pelas migrações do Django, com `CheckConstraint` e `UniqueConstraint` nos models.
- Os gatilhos, os índices de consulta e as visões ficam em `banco/02_gatilhos.sql`, `banco/03_indices.sql` e `banco/04_visoes.sql`. A migração `core/0001_objetos_do_banco` executa esses arquivos.
- `banco/01_estrutura.sql` e `banco/05_usuarios_e_permissoes.sql` completam o script entregue à disciplina.

## Consequências

- O banco usado pelo sistema e o script entregue usam os mesmos gatilhos e visões.
- O código passa a depender do PostgreSQL. A troca de banco exigiria reescrever os gatilhos.
- `01_estrutura.sql` repete a estrutura das migrações. Quem alterar um model precisa alterar também esse arquivo.
- Os testes automatizados exigem um PostgreSQL disponível e um usuário com permissão `CREATEDB`.
