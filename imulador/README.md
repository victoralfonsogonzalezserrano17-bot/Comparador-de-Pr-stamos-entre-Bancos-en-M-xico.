# Comparador de Préstamos entre Bancos en México

Proyecto de Andrés Emiliano Cervera Aviña, Víctor Alfonso González Serrano y María Fernanda Smith Becerra.

## De qué va esto

Cuando alguien necesita un crédito, lo normal es fijarse nada más en la tasa de interés que anuncia el banco. El problema es que esa tasa no es lo que terminas pagando: le falta la comisión de apertura, el plazo influye muchísimo, y a veces hay seguros de por medio. La cifra que sí junta todo eso se llama CAT (Costo Anual Total), y por ley los bancos tienen que publicarla, pero casi nadie la usa para comparar porque no es lo que destacan en su publicidad.

Esta app hace esa comparación por ti. Le dices cuánto necesitas pedir, a cuántos meses y qué tan buen perfil crediticio tienes, y te dice con qué banco te conviene de los ocho que metimos: BBVA, Banorte, Santander, Nu, Klar, Stori, Banco Azteca y Coppel.

## Para correrla

```bash
pip install -r requirements.txt
streamlit run app.py
```

Se abre solo en el navegador (normalmente en localhost:8501, o el siguiente puerto libre si ya tienes otra instancia abierta).

## Qué hace exactamente

- Calculas tu crédito con monto, plazo y perfil de riesgo.
- Te marca cuál banco te sale más barato y cuánto te ahorras contra el más caro que de todos modos te aceptaría.
- Puedes filtrar por tipo de banco si solo te interesa comparar, digamos, neobancos.
- Si metes tu ingreso, te dice si la mensualidad se te va a ir pesada (más del 30% de lo que ganas) o está bien.
- Puedes poner dos bancos frente a frente y ver la diferencia exacta en tasa, CAT, pago mensual y costo total.
- Para cualquier banco puedes ver la tabla de amortización completa y una gráfica de cómo baja tu deuda mes con mes.
- Hay un botón para bajar la comparación en CSV.

## Los bancos que comparamos

BBVA, Banorte y Santander son la banca tradicional: tasas más bajas, pero solo si tienes buen historial. Nu, Klar y Stori son neobancos, aprueban rápido y el costo queda a la mitad. Banco Azteca y Coppel aceptan casi a cualquiera, pero ahí el CAT se dispara (llega a pasar de 100%).

**Importante:** las tasas que usamos son de ejemplo, no las que cada banco cobra hoy en la realidad. Lo decimos abierto porque no queríamos inventar que son datos oficiales cuando no lo son.

## Cómo sacamos el CAT

No usamos ninguna librería para esto, lo armamos nosotros. La idea es resolver la tasa interna de retorno del crédito: el banco presta el monto menos su comisión, y a cambio recibe los pagos mensuales fijos durante todo el plazo. Esa tasa, ya anualizada, es el CAT. Lo resolvimos por bisección porque no hay una fórmula directa para despejarla.

No es el método exacto que usa CONDUSEF (ese tiene más detalles y excepciones), pero captura lo esencial: el CAT siempre sale más alto que la tasa que anuncian, porque ahí sí entran las comisiones.

## Cómo está organizado el código

```
app.py                     la interfaz, hecha con Streamlit
.streamlit/config.toml     los colores y el tema
data/bancos_mx.json        los datos de los 8 bancos
logic/tasas_mx.py          las fórmulas: GAT, amortización y CAT
requirements.txt           lo que hay que instalar
```

Separamos la lógica de la interfaz a propósito. Si mañana queremos cambiarle el diseño a la app, las fórmulas ni se tocan. Y si queremos agregar un banco, es nada más meterlo al JSON.

## Qué le falta

- Conectar tasas reales en vez de las de ejemplo (CONDUSEF tiene un comparador público que podríamos usar como referencia).
- Que el CAT no considere seguros obligatorios todavía.
- El perfil de riesgo lo pone el usuario a mano, no checa un buró de crédito de verdad.
- Guardar comparaciones anteriores estaría bien para no perder lo que ya calculaste.

Por ahora es una herramienta educativa para entender por qué el CAT importa, no algo para tomar la decisión final de un crédito.


## Próximos pasos sugeridos

- Guardar el historial de partidas (CSV o base de datos ligera).
- Modo "varios jugadores" comparando resultados.
- Afinar el CAT para que coincida más de cerca con la metodología de CONDUSEF.
