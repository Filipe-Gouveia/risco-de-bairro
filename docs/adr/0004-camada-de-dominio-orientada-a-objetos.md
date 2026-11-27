# ADR 0004: Camada de domínio orientada a objetos

- **Status:** Proposto
- **Data:** 2026-11-24

## Contexto

Algumas regras do Documento de Requisitos variam conforme o caso:

- cada status de ocorrência permite ações diferentes;
- cada formato de arquivo é validado e limpo de um jeito;
- o alerta usa o raio de 500 m ou o bairro inteiro;
- cada perfil leva a uma área diferente.

Escritas nos services com `if/elif`, essas regras ficariam longas e difíceis de testar. A disciplina de Programação também avalia os pilares da orientação a objetos.

## Decisão

- Cada app pode ter o pacote `dominio/`, com classes Python sem ORM e sem HTTP.
- Os comportamentos que variam usam herança e polimorfismo:
  - `EstadoDaOcorrencia`, no padrão State;
  - `TipoDeArquivo`;
  - `CriterioDeDestinatarios`, no padrão Strategy;
  - `PerfilDeAcesso`;
  - `Geocodificador`.
- Os valores com regra própria são objetos encapsulados: `Cpf`, `Telefone`, `Coordenada` e `MensagemDeAlerta`.
- Os services continuam sendo a porta de entrada das regras e coordenam o domínio com o ORM.

## Consequências

- As regras de domínio têm testes rápidos, com `SimpleTestCase`, sem banco.
- Trocar um serviço externo é trocar a classe, como no `GeocodificadorFalso` dos testes.
- Há mais arquivos e uma camada a mais para quem chega ao projeto.
