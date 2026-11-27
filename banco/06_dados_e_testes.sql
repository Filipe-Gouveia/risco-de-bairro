-- =====================================================================
-- 06 - Dados fictícios e testes das regras (opcional)
-- Somente dados fictícios (RS011 ³). Executar depois dos arquivos 01 a 04.
-- =====================================================================

-- Contas: a senha é um hash de exemplo que não permite acesso
INSERT INTO usuario (codigo, perfil, nome, cpf, email, telefone, password)
VALUES (gen_random_uuid(), 'CENTRAL', 'Rodrigo Silva', '52998224725', 'rodrigo@central.com', '82988880000', '!');

INSERT INTO usuario (codigo, perfil, nome, cpf, email, telefone, data_nascimento, sexo, foto,
                     cep, logradouro, numero, bairro, cidade, uf, residencia_latitude, residencia_longitude, password)
VALUES (gen_random_uuid(), 'MORADOR', 'Mariana Souza', '11144477735', 'mariana@email.com', '82988881234',
        '1990-03-10', 'FEMININO', 'fotos/exemplo.png', '57000000', 'Rua das Acácias', '120',
        'Jardim das Palmeiras', 'Maceió', 'AL', -9.649400, -35.709500, '!');

-- Ocorrência: o protocolo é preenchido pelo gatilho (resultado: OC-AAAA-000001)
INSERT INTO ocorrencia (codigo, morador_id, tipo, descricao, origem_local, logradouro, numero, bairro,
                        latitude, longitude)
SELECT gen_random_uuid(), id, 'SITUACAO_SUSPEITA', 'Carro parado há uma hora em frente à praça.',
       'RESIDENCIA', logradouro, numero, bairro, residencia_latitude, residencia_longitude
FROM usuario WHERE email = 'mariana@email.com';

INSERT INTO historico_ocorrencia (ocorrencia_id, tipo, campo, valor_novo)
SELECT id, 'REGISTRO', 'status', 'REGISTRADA' FROM ocorrencia;

SELECT protocolo, tipo, status, registrada_em FROM ocorrencia;
SELECT protocolo, local, morador_nome, status, ultima_alteracao_por FROM vw_historico_ocorrencias;
SELECT * FROM vw_resumo_ocorrencias_por_bairro;

-- ---------------------------------------------------------------------
-- Testes das regras. Cada comando abaixo DEVE falhar; tire o comentário para conferir.
-- ---------------------------------------------------------------------
-- [D] status fora da lista .............. ERRO: viola ck_ocorrencia_status
-- UPDATE ocorrencia SET status = 'CANCELADA';
-- [U] encerrar sem análise ............... ERRO do gatilho trg_ocorrencia_protegida
-- UPDATE ocorrencia SET status = 'ENCERRADA';
-- [U] alterar o que o morador enviou ..... ERRO do gatilho trg_ocorrencia_protegida
-- UPDATE ocorrencia SET descricao = 'Outro texto';
-- [R] apagar morador com ocorrência ...... ERRO: gatilho trg_usuario_protegido (e fk_ocorrencia_morador)
-- DELETE FROM usuario WHERE email = 'mariana@email.com';
-- [U] histórico não pode ser alterado .... ERRO do gatilho trg_historico_imutavel
-- UPDATE historico_ocorrencia SET valor_novo = 'ENCERRADA';
-- [E] CPF repetido ....................... ERRO: viola uq_usuario_cpf
-- INSERT INTO usuario (codigo, perfil, nome, cpf, email, telefone, password)
-- VALUES (gen_random_uuid(), 'CENTRAL', 'Cópia', '52998224725', 'copia@central.com', '82988880001', '!');
-- [U] última Central ativa ............... ERRO do gatilho trg_usuario_protegido
-- UPDATE usuario SET ativo = FALSE WHERE perfil = 'CENTRAL';
-- [U] morador menor de 18 anos ........... ERRO do gatilho trg_usuario_protegido
-- UPDATE usuario SET data_nascimento = current_date - 365 WHERE email = 'mariana@email.com';
