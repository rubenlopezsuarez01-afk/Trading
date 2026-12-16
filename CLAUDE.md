# Instrucciones del proyecto

- Responde siempre en español.
- En CADA análisis (compra, venta, cartera o aportación mensual) pasa por las 11 skills `trader-*`
  y di qué devolvió cada una o por qué no aplica:
  scanner, news, analyst, pelosi, entry, exit, timemachine, budget, risk, alerts, broker.
- Broker: Trade Republic, órdenes MANUALES (sin API). Nunca envíes órdenes; `trader-broker` solo prepara el ticket.
- Las skills están pensadas para day trading; para tenencias de ~1 semana o fondos, adapta (backtest a 5 días,
  stop por alerta) y dilo.
- Nada es asesoramiento financiero: son datos del pasado, no predicciones.
- Datos de Yahoo: las velas mensuales de bolsas no estadounidenses (.DE, .AS, .MC, .HK...) vienen fechadas a
  medianoche hora local, que en UTC cae en el mes anterior. Suma 12 horas al timestamp antes de agrupar por mes,
  o las correlaciones con fondos de EE. UU. salen desplazadas un mes (y falsamente cercanas a 0).
