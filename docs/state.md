# Estado atual

Atualizado em: 2026-11-24

Este arquivo guarda apenas o que não está em outro lugar. Mantenha-o com cerca de 30 linhas e retire o que estiver resolvido. O status de cada documento fica no próprio documento, e o histórico fica no Git.

## Em andamento

Nada.

## Próximos passos

- Revisar as ADRs 0004 e 0005 e mudar o status para Aceito.
- Conferir as telas no navegador com o cliente e comparar com o protótipo.

## Pendências

- Validar com o cliente a interpretação: o marcador inicial do RF004 usa as coordenadas da residência, enviadas só ao próprio titular. O RS009 ¹ diz que essas coordenadas não vão a nenhum dispositivo.
- O centro do mapa (`MAPA_CENTRO_LAT/LNG`) está em Maceió. Ajustar para o bairro ou condomínio atendido quando o cliente definir.
- Residências sem coordenadas, por falha do Nominatim, não entram no alerta por raio. Agendar `python manage.py geocodificar_residencias`.
- Antes de um deploy real:
  - agendar `aplicar_retencao` uma vez por dia;
  - configurar HTTPS (RNF003) e as cópias de segurança (RNF012);
  - preencher `DJANGO_SECRET_KEY` e `DJANGO_ALLOWED_HOSTS` e rodar `check --deploy`;
  - fazer a aplicação usar a conta `riscos_app`, com menos privilégios, e rodar as migrações com `riscos_admin`.
- A `style-src` da CSP ainda aceita `'unsafe-inline'`, por causa de estilos pontuais nos templates e do Leaflet.
