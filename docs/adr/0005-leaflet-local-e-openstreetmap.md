# ADR 0005: Leaflet servido pelo próprio sistema e mapas do OpenStreetMap

- **Status:** Proposto
- **Data:** 2026-11-24

## Contexto

O RNF019 define o OpenStreetMap para o mapa do registro (RF004) e para o mapa de ocorrências (RF014). Para exibir os mapas no navegador, é preciso uma biblioteca JavaScript.

Carregar scripts de CDN sem necessidade é um risco à integridade (OWASP A08). Além disso, uma CDN fora do ar deixaria o mapa indisponível.

O mapa de calor do morador precisa ser calculado no servidor (RS009 ²), o que dispensa os plugins de calor que recebem as coordenadas no navegador.

## Decisão

- O Leaflet 1.9.4 (licença BSD-2) fica em `static/vendor/leaflet/` e é servido pelo próprio sistema.
- Somente os blocos de imagem do mapa vêm de `tile.openstreetmap.org`. A Content-Security-Policy libera só esse endereço para imagens.
- O servidor agrupa as ocorrências em células de cerca de 250 m (`GradeDeCalor`), e o navegador desenha círculos coloridos.

## Consequências

- Não há dependência de CDN para os scripts.
- Atualizar o Leaflet é copiar os arquivos de uma nova versão.
- O mapa de calor é mais simples que o de um plugin dedicado, mas não expõe as coordenadas individuais.
