-- =====================================================================
-- 04 - Visões (views)
-- =====================================================================

-- ---------------------------------------------------------------------
-- Histórico de ocorrências da Central (RF012). Usada pela tela de histórico
-- (model ResumoHistorico, somente leitura). Depois de 3 meses, a ocorrência
-- aparece só com protocolo, data, morador, local e tipo (RF012 ⁶).
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_historico_ocorrencias AS
SELECT
    o.id,
    o.codigo,
    o.protocolo,
    o.tipo,
    o.registrada_em,
    CASE WHEN o.numero <> '' THEN o.logradouro || ', ' || o.numero ELSE o.logradouro END
        || ' · ' || o.bairro                                         AS local,
    o.logradouro,
    o.bairro,
    m.nome                                                           AS morador_nome,
    CASE WHEN o.dados_eliminados_em IS NULL THEN a.risco END         AS risco,
    CASE WHEN o.dados_eliminados_em IS NULL THEN o.status END        AS status,
    obs.observacao                                                   AS resultado,
    ult.criado_em                                                    AS ultima_alteracao_em,
    CASE WHEN ult.id IS NULL THEN NULL ELSE COALESCE(r.nome, 'Sistema') END AS ultima_alteracao_por,
    (o.dados_eliminados_em IS NOT NULL)                              AS detalhes_eliminados
FROM ocorrencia o
JOIN usuario m ON m.id = o.morador_id
LEFT JOIN analise_ocorrencia a ON a.ocorrencia_id = o.id
LEFT JOIN LATERAL (
    SELECT h.id, h.criado_em, h.responsavel_id
    FROM historico_ocorrencia h
    WHERE h.ocorrencia_id = o.id
    ORDER BY h.criado_em DESC, h.id DESC
    LIMIT 1
) ult ON TRUE
LEFT JOIN usuario r ON r.id = ult.responsavel_id
LEFT JOIN LATERAL (
    SELECT h.observacao
    FROM historico_ocorrencia h
    WHERE h.ocorrencia_id = o.id AND h.tipo = 'STATUS' AND h.observacao <> ''
    ORDER BY h.criado_em DESC, h.id DESC
    LIMIT 1
) obs ON TRUE;

-- ---------------------------------------------------------------------
-- Resumo por bairro, tipo e mês, sem nenhum dado pessoal.
-- É a única estrutura liberada para a conta de relatórios (05_usuarios_e_permissoes.sql).
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_resumo_ocorrencias_por_bairro AS
SELECT
    o.bairro,
    o.tipo,
    date_trunc('month', o.registrada_em AT TIME ZONE 'America/Maceio')::date AS mes,
    count(*)                                              AS total,
    count(*) FILTER (WHERE o.status = 'ENCERRADA')        AS encerradas,
    count(a.id) FILTER (WHERE a.risco = 'ALTO')           AS risco_alto,
    count(d.id) FILTER (WHERE d.situacao = 'CONFIRMADA')  AS denuncias_falsas
FROM ocorrencia o
LEFT JOIN analise_ocorrencia a ON a.ocorrencia_id = o.id
LEFT JOIN denuncia_falsa d ON d.ocorrencia_id = o.id
GROUP BY o.bairro, o.tipo, date_trunc('month', o.registrada_em AT TIME ZONE 'America/Maceio')::date;
