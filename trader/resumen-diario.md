# Resumen diario de las mananas

Procedimiento que sigue la tarea programada "Resumen mundial diario". Responde en espanol.
Lee antes `CLAUDE.md`, `trader/config.json` y `trader/cartera.json`.

## 1. Mundo (trader-news)
- `python3 trader-news/news.py --world --hours 24 --per-feed 3 --all --dry-run --no-moves`
- Resume en 6-10 lineas: bancos centrales, EEUU, Europa/Espana, Asia (China, Japon, Corea, India),
  Latinoamerica, Africa, Oriente Medio, y los sectores que se movieron. Cita la fuente.

## 2. Mi cartera (las 11 skills)
- Noticias y SEC: `python3 trader-news/news.py --tickers VLO EEM SPY VGK EWJ --hours 24 --all --dry-run`
- Precio y stop: `python3 trader-alerts/alerts.py quote VLO SPY VGK EWJ EEM`
- Para cada accion de `cartera.json`: dias en cartera, resultado aproximado incluida la comision,
  distancia al stop, si ya se puede vender (`vender_desde`), resultados (trader-analyst) dentro del plazo.
- Veredicto por accion: MANTENER, VENDER (stop tocado, fecha cumplida con objetivo, o noticia grave)
  o CAMBIAR (solo si hay una candidata claramente mejor tras descontar 2 EUR de comisiones).
- Fondos y ETF: no se venden por noticias del dia. Solo avisa de caidas de mas del 10 % en un mes
  (momento de aportacion extra con 1 orden grande) o de un cambio estructural.

## 3. Ideas de compra (unas 10: de semanas, de un mes y de meses; o ninguna)
1. `python3 trader-scanner/scan.py universe` (si `trader/universe.txt` tiene mas de 1 dia) y
   `python3 trader-scanner/scan.py daily`.
2. `python3 trader-timemachine/swing.py --top 40 --hold H` sobre la watchlist, para tres plazos:
   semanas (H=5), un mes (H=21) y meses (H=63). 50 EUR, 1 EUR por orden. Mira `edge`: la senal
   solo aporta si su mediana supera la de cualquier dia (si no, es solo tendencia pasada).
3. Filtra: mediana neta de comisiones > 0, gana a las comisiones en >= 50 % de las senales,
   >= 10 senales, peor caso no peor que -12 %, precio y liquidez normales.
4. Para las 5 mejores: trader-news (sin resultados ni compras/OPAs pendientes en los proximos 7 dias),
   trader-analyst (resultados de la empresa), trader-pelosi (`ptr.py new`, menciones).
5. trader-exit (stop -6 %), trader-budget/trader-risk a mano: perdida en el stop + 2 EUR de comisiones
   <= 5 EUR. trader-entry y trader-broker no aplican: orden manual en Trade Republic tras las 16:00
   hora de Espana. Di si cabe 1 accion entera en 50 EUR (permite stop-loss real).
6. Si `cartera.json` tiene `margen_mes`, propon como repartirlo (diversificar vs. swing) y
   repite `swing.py --amount` con el importe propuesto: con mas importe la comision pesa menos.
7. Si ninguna pasa los filtros, dilo: "hoy ninguna idea compensa las comisiones".

## 4. Formato (corto, para leer en el movil)
- Titulo con la fecha. Secciones: Mundo, Mi cartera, Ideas (tabla: ticker, setup, mediana 5d,
  % que gana a comisiones, peor caso, stop), Que hacer hoy (1-3 lineas).
- Cierra con: "Datos del pasado, no predicciones. No es asesoramiento financiero."
- Nunca envies ordenes. No hagas commit ni push.
