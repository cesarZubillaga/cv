# La API que mató su propia sonda de vida

*[English](../api-killed-by-its-own-liveness-probe.md)*

**Fecha:** 16 de octubre de 2026 · **Impacto:** API terminada en mitad de una sesión (exit 137), panel muerto

## Resumen

El kubelet mató el contenedor de la API durante una sesión de trading. El log tenía miles
de errores `No free DB connection within 30s`, que apuntaban directamente a la base de
datos — y era el sitio equivocado donde mirar. Esos errores son *consecuencia* del
SIGTERM, no su causa. La cadena real empezaba en el navegador.

## La cadena

1. El frontend abre una ráfaga de ~30–40 `GET /api/bars/{symbol}` en un solo tick, uno por
   ticker de la watchlist.
2. Ese handler es **síncrono** (`def` con un `Depends(get_db_connection)`), así que cada
   petición ocupa un hilo del pool y luego se queda bloqueada en un semáforo de
   `DB_POOL_MAX` huecos durante hasta `DB_POOL_ACQUIRE_TIMEOUT_S`.
3. Con los valores por defecto del código — 10 huecos, 30 segundos — decenas de hilos se
   quedan bloqueados, y la contención del GIL ralentiza el propio event loop.
4. `/api/status` es `async` y **no toca la base de datos en absoluto**, pero ahora no llega
   a los plazos de 5 segundos de readiness ni a los 10 de liveness. El kubelet mata el
   contenedor.
5. Todo lo que estaba en vuelo se derriba, y *eso* es lo que escribe la avalancha de
   errores de conexión en el log.

## Por qué el log engaña

Leer el log de abajo arriba te da un problema de base de datos. No lo es: PostgreSQL
permite 100 conexiones y todo el stack usaba unas cinco. El cuello de botella es el pool
de la propia aplicación, y el disparo es el comportamiento del cliente.

La parte peligrosa es lo que la mala lectura te invita a hacer. Un `/api/status` lento
tienta a relajar los timeouts de las sondas, lo que esconde el síntoma y deja una API
saturada sirviendo un panel que se cuelga la mayor parte del tiempo.

## Resolución

Dos cambios, uno en cada lado:

- **Servidor:** `DB_POOL_MAX` 10 → 25, `DB_POOL_ACQUIRE_TIMEOUT_S` 30 → 5. Un timeout de
  adquisición corto importa tanto como el pool más grande: convierte un hilo aparcado
  medio minuto en un error rápido y visible.
- **Cliente:** el camino de respaldo del cargador por lotes lanzaba `Promise.all` sobre
  *todos* los símbolos en cuanto fallaba la petición agrupada. Ahora recorre los mismos
  grupos de tamaño fijo con la misma separación de 500 ms que el camino feliz.

Verificado reproduciendo la ráfaga: 60 peticiones concurrentes devuelven todas 200 en
≤0,78 s, y `/api/status` se queda en 77 ms.

## Qué cambié después

- **Un endpoint de salud que no toca la base de datos puede morir de hambre por su culpa
  de todas formas** — a través del pool de hilos y del GIL. «La sonda no consulta Postgres»
  no es un argumento de que la sonda sea segura.
- **Leer una avalancha de log por su primera línea, no por la más ruidosa.** El volumen de
  un error dice hasta dónde se propagó el fallo, no dónde empezó.
- **Un reintento de respaldo que se salta el límite de ritmo es un amplificador de caídas.**
  El camino degradado tiene que ser más suave que el normal, no más agresivo.
