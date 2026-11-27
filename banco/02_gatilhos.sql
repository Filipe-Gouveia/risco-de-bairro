-- =====================================================================
-- 02 - Gatilhos (triggers)
-- Regras de integridade definidas pelo usuário que um CHECK não consegue
-- expressar, porque dependem de outras linhas, da data atual ou do valor
-- anterior do registro.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1) Protocolo sequencial da ocorrência (RF004 ⁶): OC-2026-000148
-- ---------------------------------------------------------------------
CREATE SEQUENCE IF NOT EXISTS seq_protocolo_ocorrencia START WITH 1 INCREMENT BY 1;

CREATE OR REPLACE FUNCTION fn_gerar_protocolo()
RETURNS trigger AS $$
BEGIN
    NEW.protocolo := 'OC-'
        || to_char(NEW.registrada_em AT TIME ZONE 'America/Maceio', 'YYYY')
        || '-'
        || lpad(nextval('seq_protocolo_ocorrencia')::text, 6, '0');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_ocorrencia_protocolo ON ocorrencia;
CREATE TRIGGER trg_ocorrencia_protocolo
    BEFORE INSERT ON ocorrencia
    FOR EACH ROW EXECUTE FUNCTION fn_gerar_protocolo();

-- ---------------------------------------------------------------------
-- 2) Proteção da ocorrência
--    - os dados enviados pelo morador não mudam depois do envio (RF004);
--    - a descrição só pode ser apagada pelo procedimento de retenção (RNF007);
--    - só encerra depois da análise (RF010 ³);
--    - só pode ser excluída depois de 5 anos (RF012 ⁵).
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_proteger_ocorrencia()
RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.registrada_em >= now() - interval '5 years' THEN
            RAISE EXCEPTION 'A ocorrência % não pode ser excluída antes de 5 anos.', OLD.protocolo
                USING ERRCODE = 'restrict_violation';
        END IF;
        RETURN OLD;
    END IF;
    IF NEW.protocolo <> OLD.protocolo
       OR NEW.morador_id <> OLD.morador_id
       OR NEW.tipo <> OLD.tipo
       OR NEW.registrada_em <> OLD.registrada_em
       OR NEW.origem_local <> OLD.origem_local
       OR NEW.logradouro <> OLD.logradouro
       OR NEW.numero <> OLD.numero
       OR NEW.bairro <> OLD.bairro
       OR NEW.ponto_referencia <> OLD.ponto_referencia
       OR NEW.latitude IS DISTINCT FROM OLD.latitude
       OR NEW.longitude IS DISTINCT FROM OLD.longitude THEN
        RAISE EXCEPTION 'Os dados registrados na ocorrência % não podem ser alterados.', OLD.protocolo
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.descricao IS DISTINCT FROM OLD.descricao
       AND NOT (NEW.descricao IS NULL AND NEW.dados_eliminados_em IS NOT NULL) THEN
        RAISE EXCEPTION 'A descrição da ocorrência % não pode ser alterada.', OLD.protocolo
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.status = 'ENCERRADA' AND OLD.status <> 'ENCERRADA'
       AND NOT EXISTS (SELECT 1 FROM analise_ocorrencia a WHERE a.ocorrencia_id = NEW.id) THEN
        RAISE EXCEPTION 'A ocorrência % precisa ser analisada antes de ser encerrada.', OLD.protocolo
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_ocorrencia_protegida ON ocorrencia;
CREATE TRIGGER trg_ocorrencia_protegida
    BEFORE UPDATE OR DELETE ON ocorrencia
    FOR EACH ROW EXECUTE FUNCTION fn_proteger_ocorrencia();

-- ---------------------------------------------------------------------
-- 3) No máximo 5 evidências por ocorrência (RF004 ⁴)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_limitar_evidencias()
RETURNS trigger AS $$
BEGIN
    IF (SELECT count(*) FROM evidencia e WHERE e.ocorrencia_id = NEW.ocorrencia_id) >= 5 THEN
        RAISE EXCEPTION 'A ocorrência já possui 5 evidências.' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_evidencia_limite ON evidencia;
CREATE TRIGGER trg_evidencia_limite
    BEFORE INSERT ON evidencia
    FOR EACH ROW EXECUTE FUNCTION fn_limitar_evidencias();

-- ---------------------------------------------------------------------
-- 4) Histórico da ocorrência não pode ser editado nem excluído (RF012 ³ e RNF009)
--    Exceção: o procedimento de retenção apaga o histórico depois de 3 meses
--    (ou 5 anos, no caso das análises de denúncia falsa).
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_historico_ocorrencia_imutavel()
RETURNS trigger AS $$
DECLARE
    v_registrada_em timestamptz;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        RAISE EXCEPTION 'O histórico da ocorrência não pode ser alterado.' USING ERRCODE = 'restrict_violation';
    END IF;
    SELECT o.registrada_em INTO v_registrada_em FROM ocorrencia o WHERE o.id = OLD.ocorrencia_id;
    IF (OLD.tipo <> 'DENUNCIA' AND v_registrada_em < now() - interval '3 months')
       OR v_registrada_em < now() - interval '5 years' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'O histórico da ocorrência não pode ser excluído antes do prazo de retenção.'
        USING ERRCODE = 'restrict_violation';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_historico_imutavel ON historico_ocorrencia;
CREATE TRIGGER trg_historico_imutavel
    BEFORE UPDATE OR DELETE ON historico_ocorrencia
    FOR EACH ROW EXECUTE FUNCTION fn_historico_ocorrencia_imutavel();

-- ---------------------------------------------------------------------
-- 5) Análise de denúncia falsa (RF013)
--    - depois de concluída, não muda mais;
--    - não pode ser excluída antes de 5 anos.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_proteger_denuncia()
RETURNS trigger AS $$
DECLARE
    v_registrada_em timestamptz;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        IF OLD.situacao IN ('CONFIRMADA', 'NAO_CARACTERIZADA') THEN
            RAISE EXCEPTION 'A análise de denúncia já foi concluída e não pode ser alterada.'
                USING ERRCODE = 'restrict_violation';
        END IF;
        IF NEW.motivo <> OLD.motivo OR NEW.ocorrencia_id <> OLD.ocorrencia_id THEN
            RAISE EXCEPTION 'O motivo e a ocorrência da análise não podem ser alterados.'
                USING ERRCODE = 'restrict_violation';
        END IF;
        RETURN NEW;
    END IF;
    SELECT o.registrada_em INTO v_registrada_em FROM ocorrencia o WHERE o.id = OLD.ocorrencia_id;
    IF v_registrada_em < now() - interval '5 years' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'As análises de denúncia falsa não podem ser excluídas.' USING ERRCODE = 'restrict_violation';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_denuncia_protegida ON denuncia_falsa;
CREATE TRIGGER trg_denuncia_protegida
    BEFORE UPDATE OR DELETE ON denuncia_falsa
    FOR EACH ROW EXECUTE FUNCTION fn_proteger_denuncia();

-- ---------------------------------------------------------------------
-- 6) Contas de usuário (RF001 e RF011)
--    - não são excluídas fisicamente;
--    - o perfil não muda depois da criação;
--    - morador precisa ter 18 anos ou mais;
--    - a última conta ativa da Central não pode ser inativada.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_proteger_usuario()
RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'As contas não são excluídas: altere a situação para Inativa.'
            USING ERRCODE = 'restrict_violation';
    END IF;
    IF NEW.perfil = 'MORADOR' AND NEW.data_nascimento > current_date - interval '18 years' THEN
        RAISE EXCEPTION 'O morador precisa ter pelo menos 18 anos.' USING ERRCODE = 'check_violation';
    END IF;
    IF TG_OP = 'UPDATE' THEN
        IF NEW.perfil <> OLD.perfil THEN
            RAISE EXCEPTION 'O perfil de acesso não pode ser alterado.' USING ERRCODE = 'restrict_violation';
        END IF;
        IF OLD.perfil = 'CENTRAL' AND OLD.ativo AND NOT NEW.ativo
           AND NOT EXISTS (SELECT 1 FROM usuario u
                           WHERE u.perfil = 'CENTRAL' AND u.ativo AND u.id <> OLD.id) THEN
            RAISE EXCEPTION 'A última conta ativa da Central de Segurança não pode ser inativada.'
                USING ERRCODE = 'restrict_violation';
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_usuario_protegido ON usuario;
CREATE TRIGGER trg_usuario_protegido
    BEFORE INSERT OR UPDATE OR DELETE ON usuario
    FOR EACH ROW EXECUTE FUNCTION fn_proteger_usuario();

-- ---------------------------------------------------------------------
-- 7) Históricos de conta e auditoria não podem ser alterados (RF011 e RNF004)
--    A auditoria só é apagada pela retenção, depois de 6 meses (RNF007).
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_registro_imutavel()
RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' AND TG_TABLE_NAME = 'registro_auditoria'
       AND OLD.criado_em < now() - interval '6 months' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'Os registros de % não podem ser alterados nem excluídos.', TG_TABLE_NAME
        USING ERRCODE = 'restrict_violation';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_historico_conta_imutavel ON historico_conta;
CREATE TRIGGER trg_historico_conta_imutavel
    BEFORE UPDATE OR DELETE ON historico_conta
    FOR EACH ROW EXECUTE FUNCTION fn_registro_imutavel();

DROP TRIGGER IF EXISTS trg_auditoria_imutavel ON registro_auditoria;
CREATE TRIGGER trg_auditoria_imutavel
    BEFORE UPDATE OR DELETE ON registro_auditoria
    FOR EACH ROW EXECUTE FUNCTION fn_registro_imutavel();
