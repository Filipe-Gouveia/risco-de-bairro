-- =====================================================================
-- 03 - Índices
-- Campos indexados de acordo com as pesquisas mais usadas pelo sistema.
-- (As chaves primárias e os campos UNIQUE já ganham índice automaticamente.)
-- =====================================================================

-- Lista da Central (RF007) e histórico (RF012): filtro por status, ordem por data
CREATE INDEX IF NOT EXISTS ix_ocorrencia_status_registro
    ON ocorrencia (status, registrada_em DESC);

-- "Minhas ocorrências" do morador (RF006): sempre filtra pelo morador e ordena por data
CREATE INDEX IF NOT EXISTS ix_ocorrencia_morador_registro
    ON ocorrencia (morador_id, registrada_em DESC);

-- Mapa (RF014): só ocorrências com coordenadas (índice parcial)
CREATE INDEX IF NOT EXISTS ix_ocorrencia_coordenadas
    ON ocorrencia (latitude, longitude)
    WHERE latitude IS NOT NULL;

-- Destinatários do alerta pelo raio de 500 m (RF009 ⁴)
CREATE INDEX IF NOT EXISTS ix_usuario_residencia
    ON usuario (residencia_latitude, residencia_longitude)
    WHERE perfil = 'MORADOR' AND ativo;

-- Destinatários do alerta pelo bairro, sem diferenciar maiúsculas (índice de expressão)
CREATE INDEX IF NOT EXISTS ix_usuario_bairro
    ON usuario (upper(bairro))
    WHERE perfil = 'MORADOR';

-- Central de notificações (RF009 ⁶): notificações não lidas de um usuário
CREATE INDEX IF NOT EXISTS ix_notificacao_caixa
    ON notificacao (destinatario_id, lida, enviada_em DESC);

-- Retenção da auditoria (RNF007)
CREATE INDEX IF NOT EXISTS ix_auditoria_criado_em
    ON registro_auditoria (criado_em);
