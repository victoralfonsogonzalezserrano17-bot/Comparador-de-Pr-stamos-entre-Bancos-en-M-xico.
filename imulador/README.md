# Simulador de Banca, Crédito y Tasas de Interés en México

Simulador educativo donde manejas tu propio banco, defines tus tasas de
ahorro y de crédito, y compites contra perfiles reales de bancos mexicanos
(banca tradicional, neobancos/sofipos y financieras de consumo), con la
Tasa Objetivo de Banxico moviéndose según la inflación simulada.

## Cómo correrlo

```bash
cd simulador-banca-mx
pip install -r requirements.txt
streamlit run app.py
```

Se abrirá automáticamente en tu navegador (normalmente en `http://localhost:8501`).

## Estructura

```
app.py                        Dashboard principal (Streamlit)
data/bancos_mx.json           Perfiles de bancos (tasas, comisión, apetito de riesgo)
logic/tasas_mx.py             GAT nominal/real, amortización francesa y CAT
logic/mercado.py              Reparto de captación/colocación entre bancos
logic/eventos_banxico.py      Decisiones de Banxico, inflación y estacionalidad
```

## Qué hace cada pestaña

- **Comparador de bancos**: con tus tasas actuales (panel izquierdo), ves tu
  GAT Real y tu CAT contra los 8 bancos de referencia.
- **Calculadora GAT / CAT**: calculadora libre, sin depender de la simulación,
  para probar cualquier combinación de tasa/monto/plazo/comisión. Incluye
  tabla de amortización completa.
- **Simulación mensual**: cada vez que pulsas "Avanzar mes", Banxico decide
  si sube, baja o mantiene su tasa según la inflación simulada, el mercado
  reparte captación y crédito entre todos los bancos (incluido el tuyo) y
  ves cómo evoluciona tu captación, colocación, cartera vencida y utilidad neta.

## Simplificaciones del modelo (para que quede claro qué no es 100% real)

- El reparto de mercado usa una función *softmax* sobre el atractivo relativo
  de cada banco (GAT real para ahorro, CAT para crédito), no una simulación
  cliente por cliente.
- El CAT se aproxima resolviendo la tasa interna de retorno del flujo de
  pagos de un crédito de referencia ($50,000 a 24 meses); no reproduce el
  cálculo regulatorio exacto de CONDUSEF.
- La utilidad mensual se calcula sobre los flujos nuevos del mes (no lleva
  un balance acumulado completo tipo balance general).

## Próximos pasos sugeridos

- Guardar el historial de partidas (CSV o base de datos ligera).
- Modo "varios jugadores" comparando resultados.
- Afinar el CAT para que coincida más de cerca con la metodología de CONDUSEF.
