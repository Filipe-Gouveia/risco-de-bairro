# PRD 0001: Sistema de Gerenciamento de Riscos de Bairro

- **Status:** Aceito
- **Data:** 2026-11-24
- **Origem:** Documento de Requisitos v2.5, validado com o cliente (Prof. Mozart Melo), e protótipo das 21 telas
- **Especificações:**
  - [fundação](../specs/0001-fundacao.md)
  - [contas e acesso](../specs/0002-contas-e-acesso.md)
  - [gestão de usuários](../specs/0003-gestao-de-usuarios.md)
  - [registro de ocorrências](../specs/0004-registro-de-ocorrencias.md)
  - [consulta de ocorrências](../specs/0005-consulta-de-ocorrencias.md)
  - [atendimento pela Central](../specs/0006-atendimento-pela-central.md)
  - [notificações e alertas](../specs/0007-notificacoes-e-alertas.md)
  - [mapa de ocorrências](../specs/0008-mapa-de-ocorrencias.md)
  - [retenção e auditoria](../specs/0009-retencao-e-auditoria.md)
  - [banco de dados](../specs/0010-banco-de-dados.md)

## Objetivo

Permitir que os moradores de um bairro ou condomínio registrem situações de risco e acompanhem o atendimento. A Central de Segurança analisa as ocorrências, classifica o risco, atualiza o status, avisa os moradores próximos e acompanha possíveis denúncias falsas.

## Perfis de uso

| Perfil | Quem é | O que precisa fazer |
|---|---|---|
| Morador | Pessoa maior de 18 anos que mora na área atendida e se cadastra pelo aplicativo | Cuidar da própria conta, registrar e acompanhar as próprias ocorrências, ler notificações e ver o mapa de calor |
| Central de Segurança | Equipe da segurança privada, com conta criada por outro usuário da Central | Ver, analisar e atualizar as ocorrências, emitir alertas, gerenciar contas, consultar o histórico, tratar denúncias falsas e ver o mapa completo |

Não existe perfil de administrador. O perfil é definido na criação da conta e não muda.

## Requisitos funcionais

Os códigos são os mesmos do Documento de Requisitos v2.5.

### Contas e acesso

- **RF001:** O morador cria a própria conta informando nome, CPF, endereço (com busca pelo CEP), telefone, e-mail, data de nascimento, sexo, foto e senha com confirmação. Todos os campos são obrigatórios. CPF e e-mail são únicos, e a idade mínima é de 18 anos.
- **RF002:** O usuário entra com CPF ou e-mail e senha e é levado à área do seu perfil. Os erros mostram uma mensagem genérica. Contas inativas não entram, e a sessão expira após 30 minutos sem uso.
- **RF003:** O morador altera nome, endereço, telefone, e-mail, foto e senha. CPF, data de nascimento e sexo só são exibidos. O morador não exclui nem inativa a própria conta.
- **RF011:** A Central lista, pesquisa, visualiza, edita, ativa e inativa contas e cria contas da Central com senha temporária. Ninguém inativa a própria conta nem a última conta ativa da Central.

### Ocorrências

- **RF004:** O morador registra uma ocorrência com tipo, local (mapa e texto), descrição de até 1.000 caracteres e até 5 evidências. O sistema gera o protocolo sequencial e grava a data e a hora.
- **RF005:** Os detalhes mostram os dados registrados, o status, o histórico e as evidências. Somente a Central vê os dados do morador e a análise interna.
- **RF006:** O morador lista as próprias ocorrências, com pesquisa por protocolo e filtros por tipo, status e período.
- **RF007:** A Central lista todas as ocorrências, com pesquisa e filtros por tipo, status, risco, período e localização.

### Atendimento

- **RF008:** A Central classifica o risco (Baixo, Médio ou Alto) e registra as observações internas e a necessidade de verificação adicional.
- **RF010:** A Central muda o status manualmente. O retorno a um status anterior exige justificativa, e o encerramento exige a análise.
- **RF012:** A Central consulta o histórico das ocorrências, com os filtros de pesquisa. O histórico é somente leitura.
- **RF013:** A Central registra e conclui a análise de possíveis denúncias falsas, sem aplicar penalidades.

### Comunicação e mapa

- **RF009:** O morador recebe uma notificação a cada mudança de status. A Central emite alertas para os moradores com residência a até 500 m, ou para todo o bairro quando a ocorrência não tem coordenadas.
- **RF014:** A Central vê o mapa com o mapa de calor e os marcadores. O morador vê só o mapa de calor.

## Requisitos não funcionais

O Documento de Requisitos v2.5 tem 20 RNFs e 12 RSs. Os que orientam o código são estes:

- **RNF001 (acesso por perfil):** As permissões são verificadas no servidor a cada requisição. Ver [`docs/arquitetura.md`](../arquitetura.md).
- **RNF002 e RS003 (credenciais):**
  - as senhas são guardadas com Argon2;
  - a senha tem no mínimo 8 caracteres, com letras e números;
  - após 5 tentativas erradas em 15 minutos, o acesso fica bloqueado por 15 minutos (RS001).
- **RNF004 (auditoria):** Os eventos de segurança são registrados, sem senhas.
- **RNF007 (retenção):**
  - os detalhes da ocorrência ficam guardados por 3 meses;
  - o resumo da ocorrência e as análises de denúncia, por 5 anos;
  - as notificações, por 1 semana;
  - a auditoria, por 6 meses.
- **RNF008 e RS009 (identidade):** Os alertas mostram só o nome da rua, e o mapa do morador não traz as coordenadas exatas.
- **RNF009 (integridade):** O protocolo é único e sequencial, e o histórico não pode ser alterado. Essas regras também são protegidas no banco.
- **RNF013 (plataformas):** O morador usa uma interface de celular com no mínimo 360 px de largura. A Central usa o computador.
- **RNF016 e RS007 (arquivos):**
  - o tipo do arquivo é verificado pelo conteúdo real;
  - os metadados de imagens e vídeos são removidos;
  - os arquivos ficam fora de pastas públicas.
- **RNF017 (idioma e hora):** A interface está em português, as datas no formato DD/MM/AAAA e a hora no horário de Brasília.
- **RNF019 (serviços externos):**
  - OpenStreetMap para os mapas;
  - Nominatim, com no máximo uma consulta por segundo;
  - ViaCEP, recebendo somente o CEP.
- **RS006 (injeção):** O sistema usa o ORM, o escape automático dos templates, CSRF e Content-Security-Policy.
- **RS011 (credenciais técnicas):** As credenciais ficam no `.env`, e os testes usam somente dados fictícios.

## Fora do escopo desta versão

- Recuperação de senha, que ainda não foi aprovada pelo cliente (RF002, OBSERVAÇÃO).
- Envio de e-mail, SMS ou notificação push. A comunicação é só pela central de notificações do aplicativo (RF009 ⁵).
- Multas, penalidades ou bloqueios por denúncia falsa (RF013 ⁶).
- Aplicativo nativo de celular. Nesta etapa, é uma aplicação web que simula o aplicativo (RNF013).
- Cópias de segurança automáticas (RNF012) e implantação em produção com HTTPS (RNF003). As configurações estão prontas, mas a infraestrutura não faz parte do trabalho.

## Critérios de conclusão

1. Um morador consegue, pelo navegador:
   - criar a conta;
   - registrar uma ocorrência com evidência;
   - receber a notificação de status;
   - consultar o detalhe e o mapa de calor.
2. Um usuário da Central consegue fazer o ciclo completo:
   - analisar;
   - mudar o status até "Encerrada";
   - emitir alerta;
   - registrar denúncia falsa;
   - criar outra conta da Central.
3. `python manage.py test` passa, incluindo os testes de arquitetura e dos gatilhos do banco.
4. O script de `banco/` executa sem erros em um PostgreSQL 16 vazio.
