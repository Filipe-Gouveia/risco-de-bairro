# ADR 0002: Modelo de usuário customizado e autenticação por CPF ou e-mail

- **Status:** Aceito
- **Data:** 2026-11-24

## Contexto

O sistema tem dois perfis fixos, Morador e Central de Segurança, e nenhum administrador (RF011 ²). O acesso é feito por CPF ou e-mail (RF002 ¹). O cadastro do morador tem campos próprios: endereço, foto, nascimento, sexo e coordenadas da residência.

O `AbstractUser` do Django traz `username`, grupos, permissões e o Django Admin, que este sistema não usa.

O `LoginView` do Django é uma generic view, o que a [ADR 0001](0001-mvt-com-camada-de-service.md) não permite.

## Decisão

- O app `contas` tem o modelo `Usuario`, que herda de `AbstractBaseUser`. Ele tem o campo `perfil` (`MORADOR` ou `CENTRAL`) e não tem `PermissionsMixin`.
- `AUTH_USER_MODEL = "contas.Usuario"`, com `USERNAME_FIELD = "cpf"`.
- `contas.backends.CpfOuEmailBackend` autentica pelo CPF, quando o valor tem só dígitos, ou pelo e-mail, quando contém “@”. Contas inativas não autenticam e perdem a sessão na próxima requisição.
- `django.contrib.admin` não é instalado. A primeira conta da Central é criada pelo comando `criar_central_inicial`.
- As views de entrar e sair herdam de `View`. `login()` e `logout()` são chamados na view, que é a exceção esperada à delegação para services.
- As senhas usam o `Argon2PasswordHasher` (RS003).

## Consequências

- As permissões são decididas pelo perfil, com os mixins de `core/mixins.py`, e não por grupos do Django.
- Não há Django Admin para consertar dados. Todo ajuste passa pelas telas ou pelos comandos, que usam os services.
- O pacote `argon2-cffi` passa a ser dependência obrigatória.
