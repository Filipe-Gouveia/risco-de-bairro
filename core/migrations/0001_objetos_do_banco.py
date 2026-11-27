"""Cria no banco os gatilhos, índices e visões do diretório `banco/`.

São os mesmos arquivos entregues na disciplina de Banco de Dados, de modo que o
banco usado pelo sistema e o script entregue não fiquem diferentes.
"""

from pathlib import Path

from django.db import migrations

PASTA_BANCO = Path(__file__).resolve().parents[2] / "banco"
ARQUIVOS = ["02_gatilhos.sql", "03_indices.sql", "04_visoes.sql"]

DESFAZER = """
DROP VIEW IF EXISTS vw_resumo_ocorrencias_por_bairro;
DROP VIEW IF EXISTS vw_historico_ocorrencias;
DROP INDEX IF EXISTS ix_ocorrencia_status_registro, ix_ocorrencia_morador_registro, ix_ocorrencia_coordenadas,
    ix_usuario_residencia, ix_usuario_bairro, ix_notificacao_caixa, ix_auditoria_criado_em;
DROP TRIGGER IF EXISTS trg_ocorrencia_protocolo ON ocorrencia;
DROP TRIGGER IF EXISTS trg_ocorrencia_protegida ON ocorrencia;
DROP TRIGGER IF EXISTS trg_evidencia_limite ON evidencia;
DROP TRIGGER IF EXISTS trg_historico_imutavel ON historico_ocorrencia;
DROP TRIGGER IF EXISTS trg_denuncia_protegida ON denuncia_falsa;
DROP TRIGGER IF EXISTS trg_usuario_protegido ON usuario;
DROP TRIGGER IF EXISTS trg_historico_conta_imutavel ON historico_conta;
DROP TRIGGER IF EXISTS trg_auditoria_imutavel ON registro_auditoria;
DROP FUNCTION IF EXISTS fn_gerar_protocolo, fn_proteger_ocorrencia, fn_limitar_evidencias,
    fn_historico_ocorrencia_imutavel, fn_proteger_denuncia, fn_proteger_usuario, fn_registro_imutavel;
DROP SEQUENCE IF EXISTS seq_protocolo_ocorrencia;
"""


def _ler(nome: str) -> str:
    return (PASTA_BANCO / nome).read_text(encoding="utf-8")


class Migration(migrations.Migration):
    dependencies = [
        ("contas", "0001_initial"),
        ("auditoria", "0001_initial"),
        ("ocorrencias", "0001_initial"),
        ("notificacoes", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql="\n".join(_ler(nome) for nome in ARQUIVOS), reverse_sql=DESFAZER),
    ]
