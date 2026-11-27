-- =====================================================================
-- 00 - Banco de dados e conta dona das estruturas
-- Executar conectado como superusuário (postgres), no banco "postgres".
-- No DBeaver: conexão do postgres > abrir este arquivo > Executar script (Alt+X),
-- com o Auto-commit ligado (CREATE DATABASE não roda dentro de transação).
-- Troque a senha antes de usar fora do computador de desenvolvimento (RS011 ²).
-- =====================================================================
CREATE ROLE riscos_admin LOGIN CREATEDB PASSWORD 'TroqueEstaSenha_Admin1';
COMMENT ON ROLE riscos_admin IS 'Dona das tabelas. Usada só para criar e alterar a estrutura (migrações).';

CREATE DATABASE riscos_bairro
    OWNER riscos_admin
    ENCODING 'UTF8'
    TEMPLATE template0;
