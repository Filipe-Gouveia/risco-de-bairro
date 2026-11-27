# Spec 0003: Gestão de usuários pela Central

- **Status:** Implementado
- **Requisitos:** RF011, RS010 e RNF004
- **Depende de:** [Spec 0002](0002-contas-e-acesso.md)

## `UsuarioService`

| Método | Regra |
|---|---|
| `listar(busca, perfil, situacao, pagina)` | Pesquisa por nome, e-mail ou CPF, mesmo com o CPF completo. 20 por página |
| `obter(codigo)` | Levanta `UsuarioNaoEncontrado` |
| `atualizar(codigo, dados, responsavel)` | Altera nome, CPF, e-mail e telefone. Para o Morador, também nascimento e sexo. Mantém a unicidade, ignorando a própria conta. Grava o histórico e a auditoria |
| `alterar_situacao(codigo, ativa, responsavel)` | Ativa ou inativa a conta. Impede inativar a própria conta e a última conta ativa da Central, com `select_for_update` |
| `criar_central(nome, cpf, email, telefone, responsavel)` | Cria a conta com perfil `CENTRAL` e devolve a senha temporária (`GeradorDeSenhaTemporaria`, no formato `Abc-12d-Xy3`) |

## Rotas (acesso: Central)

| Rota | Nome | View |
|---|---|---|
| `/central/usuarios/` | `usuarios` | `UsuarioListView` |
| `/central/usuarios/novo/` | `usuario_novo` | `UsuarioCentralCreateView` |
| `/central/usuarios/senha-temporaria/` | `senha_temporaria` | `SenhaTemporariaView` |
| `/central/usuarios/<uuid>/` | `usuario_detalhe` | `UsuarioDetailView` |
| `/central/usuarios/<uuid>/editar/` | `usuario_editar` | `UsuarioUpdateView` |
| `/central/usuarios/<uuid>/situacao/` | `usuario_situacao` | `UsuarioSituacaoView` (POST) |

## Comportamento

- A lista mostra o CPF mascarado (`***.456.789-**`). O CPF completo aparece em “Visualizar” e “Editar” (RS010 ²).
- **Senha temporária:**
  - depois da criação, a senha vai para a sessão e a view redireciona para `senha_temporaria`;
  - essa view tira a senha da sessão ao exibi-la, com `Cache-Control: no-store`. Uma segunda visita volta para a lista.
- O perfil não pode ser alterado: o campo não existe no formulário, e o banco recusa a mudança.
- A primeira conta da Central é criada com `python manage.py criar_central_inicial --nome ... --cpf ... --email ... --telefone ...`.

## Testes

- [x] A lista mostra o CPF mascarado e a pesquisa encontra o CPF completo.
- [x] A Central não inativa a própria conta nem a última conta ativa da Central.
- [x] Inativar uma conta grava o histórico e a auditoria.
- [x] A nova conta da Central tem senha exibida uma única vez e troca obrigatória no primeiro acesso.
- [x] A edição recusa o CPF de outra conta.
- [x] O morador recebe 403 nas telas de gestão.
