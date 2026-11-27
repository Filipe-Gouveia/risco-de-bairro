# Spec 0002: Contas e acesso

- **Status:** Implementado
- **Requisitos:** RF001, RF002 e RF003; RS001, RS002, RS003 e RS004
- **Decisões:** [ADR 0002](../adr/0002-modelo-de-usuario-customizado.md), [ADR 0004](../adr/0004-camada-de-dominio-orientada-a-objetos.md)
- **Depende de:** [Spec 0001](0001-fundacao.md)

## Modelo `Usuario` (`usuario`)

| Campo | Tipo | Regras |
|---|---|---|
| `codigo` | `UUIDField(unique)` | Usado nos endereços (RS005 ²) |
| `perfil` | `CharField` | `MORADOR` ou `CENTRAL`. Não muda depois da criação (gatilho) |
| `nome`, `cpf`, `email`, `telefone` | `CharField` / `EmailField` | `cpf` com 11 dígitos e único; `email` em minúsculas e único |
| `data_nascimento`, `sexo`, `foto`, endereço | — | Obrigatórios para o morador (`ck_usuario_morador_completo`). A Central não tem esses dados |
| `residencia_latitude/longitude` | `Decimal(9,6)` | Obtidas pelo Nominatim e usadas só no servidor (RS009 ¹) |
| `is_active` (coluna `ativo`) | `Boolean` | Situação Ativa ou Inativa |
| `deve_trocar_senha` | `Boolean` | Verdadeiro para a senha temporária (RF011 ⁶) |

Tabelas auxiliares:

- `HistoricoConta`: operação, campo, valor anterior, valor novo e responsável.
- `TentativaAcesso`: tipo, resumo SHA-256 do CPF ou e-mail, origem e sucesso.

## Domínio

| Classe | Regra |
|---|---|
| `Cpf` | Valida os dígitos verificadores. Oferece `formatado` e `mascarado` |
| `Telefone` | 11 dígitos no formato (00) 00000-0000 |
| `PoliticaDeSenha` | Mínimo de 8 caracteres, com letras e números |
| `LimiteDeTentativas` | 5 falhas em 15 minutos bloqueiam por 15 minutos |
| `PerfilMorador` / `PerfilCentral` | Rota inicial e layout de cada perfil |
| `Geocodificador` | Nominatim (1 consulta/s), desativado ou falso |

## Services

| Service | Método | Regra |
|---|---|---|
| `CadastroService` | `cadastrar_morador(dados, foto, origem)` | Valida CPF, e-mail e idade de 18 anos, além da senha e da foto (conteúdo real e sem EXIF). Grava o histórico e geocodifica a residência. Bloqueia a origem após 5 duplicidades (RS002) |
| `AutenticacaoService` | `autenticar(identificador, senha, origem)` | Usa o limite de tentativas por identificador e por origem e audita o acesso. Mensagens: `CredenciaisInvalidas` (genérica) e `MuitasTentativas` |
| `ContaService` | `atualizar_minha_conta(...)` | Altera só os campos editáveis, com histórico de cada um. A troca de senha exige a senha atual |
| `ContaService` | `trocar_senha_temporaria(usuario, nova)` | Limpa `deve_trocar_senha` |
| `ContaService` | `obter_foto(codigo, solicitante)` | Entrega a foto só ao titular ou à Central |

## Rotas (`app_name = "contas"`)

| Rota | Nome | View | Acesso |
|---|---|---|---|
| `/entrar/` | `entrar` | `EntrarView` | Público (layout de celular) |
| `/central/entrar/` | `entrar_central` | `EntrarCentralView` | Público (layout de computador) |
| `/sair/` | `sair` | `SairView` (só POST) | Autenticado |
| `/cadastro/` | `cadastro` | `CadastroView` | Público |
| `/privacidade/` | `privacidade` | `PoliticaPrivacidadeView` | Público (RNF006) |
| `/conta/` | `minha_conta` | `MinhaContaView` | Morador |
| `/trocar-senha/` | `trocar_senha` | `TrocarSenhaView` | Autenticado com senha temporária |
| `/usuarios/<uuid>/foto/` | `foto` | `FotoUsuarioView` | Titular ou Central |

## Comportamento

- **Acesso:**
  - depois do acesso, a view chama `login()` e leva o usuário a `perfil_de(usuario).rota_inicial`, ou ao `next`, se ele for interno;
  - campo vazio, senha errada, conta inexistente e conta inativa mostram a mesma mensagem: “CPF/e-mail ou senha inválidos.”
- **Troca de senha:** a troca em “Minha conta” chama `update_session_auth_hash`. A sessão atual continua, e as demais sessões da conta são encerradas (RS004 ³).
- **Senha temporária:** o `TrocaDeSenhaObrigatoriaMiddleware` leva quem ainda está com a senha temporária para `/trocar-senha/`.
- **Endereço:** o `static/js/viacep.js` envia somente o CEP ao ViaCEP. Se o serviço falhar, o usuário preenche o endereço manualmente.

## Testes

- [x] O CPF com dígito verificador errado e com dígitos repetidos é recusado, e o atributo privado não fica acessível.
- [x] O cadastro guarda o hash da senha, a foto e o histórico.
- [x] O CPF ou o e-mail duplicado e o menor de 18 anos são recusados.
- [x] Cinco duplicidades da mesma origem bloqueiam o cadastro (RS002).
- [x] O acesso funciona por e-mail ou CPF com máscara, e cada perfil vai à sua área.
- [x] Senha errada, conta inexistente e conta inativa recebem a mesma mensagem.
- [x] Cinco falhas bloqueiam até a senha certa, com registro na auditoria.
- [x] O `next` externo é ignorado, e o interno é respeitado.
- [x] Sair só funciona por POST.
- [x] Uma conta inativada perde a sessão.
- [x] Trocar a senha encerra as outras sessões.
- [x] O formulário não altera o CPF.
- [x] Um morador não vê a foto de outro morador.
