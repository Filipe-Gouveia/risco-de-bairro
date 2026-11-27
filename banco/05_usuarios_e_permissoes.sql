-- =====================================================================
-- 05 - Contas de acesso e permissões
-- Executar como superusuário (postgres), conectado ao banco riscos_bairro.
-- No DBeaver: conexão do postgres > banco riscos_bairro > abrir este arquivo > Alt+X.
--
-- Princípio do menor privilégio (RS011 ¹): cada conta só recebe o necessário.
--   riscos_admin ..... dona das tabelas (criada no arquivo 00)
--   riscos_app ....... usada pelo sistema no dia a dia: lê e grava, sem alterar a estrutura
--   riscos_relatorio . somente leitura do resumo por bairro, sem nenhum dado pessoal
-- As senhas abaixo são de exemplo: troque antes de usar (RS011 ²).
-- =====================================================================

-- 1) Grupos (papéis sem login): as permissões ficam nos grupos, não nas pessoas.
--    Os papéis valem para o servidor inteiro; o IF NOT EXISTS permite executar
--    o arquivo de novo sem erro (por exemplo, em outro banco de teste).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grp_aplicacao') THEN
        CREATE ROLE grp_aplicacao NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grp_consulta') THEN
        CREATE ROLE grp_consulta NOLOGIN;
    END IF;
END
$$;

-- 2) Contas com login
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'riscos_app') THEN
        CREATE ROLE riscos_app LOGIN PASSWORD 'TroqueEstaSenha_App1'
            IN ROLE grp_aplicacao
            CONNECTION LIMIT 50;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'riscos_relatorio') THEN
        CREATE ROLE riscos_relatorio LOGIN PASSWORD 'TroqueEstaSenha_Rel1'
            IN ROLE grp_consulta
            CONNECTION LIMIT 3
            VALID UNTIL '2027-12-31';
    END IF;
END
$$;

-- 3) Ninguém além dos grupos acessa o banco e o esquema.
--    current_database() é o banco em que o script está sendo executado (riscos_bairro).
DO $$
BEGIN
    EXECUTE format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database());
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO grp_aplicacao, grp_consulta', current_database());
END
$$;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO grp_aplicacao, grp_consulta;

-- 4) Aplicação: lê, insere e altera os dados
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO grp_aplicacao;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO grp_aplicacao;

--    Históricos e auditoria só recebem novos registros: sem UPDATE (RNF004 e RNF009)
REVOKE UPDATE ON historico_ocorrencia, historico_conta, registro_auditoria FROM grp_aplicacao;

--    DELETE só onde o procedimento de retenção apaga dados (RNF007).
--    Mesmo assim, os gatilhos do arquivo 02 só deixam apagar depois do prazo.
--    A tabela usuario NÃO recebe DELETE: contas nunca são excluídas (RF011).
GRANT DELETE ON evidencia, analise_ocorrencia, historico_ocorrencia, denuncia_falsa, ocorrencia,
                alerta, notificacao, tentativa_acesso, registro_auditoria
    TO grp_aplicacao;

--    Tabelas internas do Django (sessões), quando o banco foi criado pelas migrações
DO $$
BEGIN
    IF to_regclass('public.django_session') IS NOT NULL THEN
        EXECUTE 'GRANT DELETE ON django_session TO grp_aplicacao';
    END IF;
END
$$;

-- 5) Relatórios: somente a visão agregada, sem nome, CPF, endereço ou telefone (RNF008)
GRANT SELECT ON vw_resumo_ocorrencias_por_bairro TO grp_consulta;

-- 6) Tabelas criadas no futuro pela conta dona recebem as mesmas permissões
ALTER DEFAULT PRIVILEGES FOR ROLE riscos_admin IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE ON TABLES TO grp_aplicacao;
ALTER DEFAULT PRIVILEGES FOR ROLE riscos_admin IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO grp_aplicacao;
