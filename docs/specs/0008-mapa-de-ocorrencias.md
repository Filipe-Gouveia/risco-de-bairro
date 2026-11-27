# Spec 0008: Mapa de ocorrências

- **Status:** Implementado
- **Requisitos:** RF014, RS009 e RNF019
- **Decisões:** [ADR 0005](../adr/0005-leaflet-local-e-openstreetmap.md)
- **Depende de:** [Spec 0005](0005-consulta-de-ocorrencias.md)

## `MapaService`

| Método | Regra |
|---|---|
| `calor_para_morador()` | Ocorrências com coordenadas dos últimos 3 meses, agrupadas pela `GradeDeCalor` (células de cerca de 250 m). Devolve só `{"calor": [...]}` |
| `dados_para_central(filtros)` | Total, células de calor e marcadores (protocolo, tipo, data, status, coordenadas e link do detalhe), com os filtros de período, tipo, risco e status |

Os níveis da legenda são:

- baixa: 1 a 2 ocorrências;
- média: 3 a 5 ocorrências;
- alta: 6 ou mais.

Ao tocar em uma área, o mapa mostra a quantidade de ocorrências (RF014 ³). As ocorrências sem coordenadas ficam só nas listas (RF014 ²).

## Rotas

| Rota | Nome | Acesso |
|---|---|---|
| `/mapa/` e `/mapa/dados/` | `mapa`, `mapa_dados` | Morador |
| `/central/mapa/` e `/central/mapa/dados/` | `central_mapa`, `central_mapa_dados` | Central |

`static/js/mapa_calor.js` desenha as camadas com o Leaflet. Na Central, há a alternância “Mapa de calor / Marcadores / Ambos”. Se o mapa não carregar, aparece um aviso no lugar.

## Testes

- [x] O morador recebe só as células, sem as coordenadas exatas.
- [x] A Central recebe os marcadores.
- [x] O morador não acessa os dados da Central (403).
