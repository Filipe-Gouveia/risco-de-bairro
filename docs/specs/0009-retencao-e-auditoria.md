# Spec 0009: Retenção de dados e auditoria

- **Status:** Implementado
- **Requisitos:** RNF004, RNF007 e RS011
- **Depende de:** [Spec 0006](0006-atendimento-pela-central.md), [Spec 0007](0007-notificacoes-e-alertas.md)

## Auditoria (`RegistroAuditoria`)

`AuditoriaService.registrar(evento, resultado, usuario, origem, detalhe)` grava estes eventos:

- acesso realizado, recusado e bloqueado;
- cadastro bloqueado;
- saída;
- acesso negado;
- criação de conta da Central;
- alteração de dados e de situação;
- troca de senha.

O detalhe não leva senha nem CPF, e as quebras de linha são retiradas. O banco não deixa alterar os registros.

## Retenção (`RetencaoService` e `PoliticaDeRetencao`)

Comando para agendar uma vez por dia: `python manage.py aplicar_retencao`.

| Dado | Prazo | O que acontece |
|---|---|---|
| Detalhes da ocorrência | 3 meses | Apaga a descrição, as evidências (inclusive os arquivos), a análise e o histórico. A ocorrência fica com protocolo, data, morador, local e tipo |
| Histórico de denúncia e análise de denúncia | 5 anos | Apagados com o registro resumido |
| Registro resumido da ocorrência | 5 anos | Excluído |
| Notificações e alertas | 1 semana | Excluídos |
| Auditoria | 6 meses | Excluída. O gatilho só permite apagar depois do prazo |

Os gatilhos do banco recusam a exclusão antes dos prazos, mesmo fora da aplicação.

## Testes

- [x] A retenção resume só as ocorrências com mais de 3 meses e mantém o histórico da denúncia.
- [x] Os eventos de acesso negado, bloqueio, criação de conta e mudança de situação são auditados (testes das specs 0002 e 0003).
