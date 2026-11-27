---
title: DM-1 Guía de Misión para Estudiantes
---

# Misión DM-1 Cuenta Regresiva — Guía para Estudiantes

**Tu misión:** demostrar que tu nave puede reportar su propia salud.

**Tu papel:** controlador de vuelo. Vigilas los números de tu nave, se los reportas a FLIGHT (el director de
vuelo) y dices GO o NO-GO.

## El espacio en un minuto

- **El espacio empieza a unos 100 km de altura.** Está más cerca que muchos viajes en carretera.
- **Una órbita es ir cayendo alrededor de la Tierra.** Si vas de lado lo bastante rápido (unos 7.7 km/s,
  28,000 km/h), el suelo se curva tan rápido como tú caes. Pruébalo en el [Simulador de órbitas](orbit.html?lang=es).
- **La estación espacial le da la vuelta a la Tierra cada 93 minutos,** así que ve unos 16 amaneceres al día.
- **El espacio es duro para las máquinas:** no hay aire que se lleve el calor, hay cambios fuertes entre sol y
  sombra, y hay radiación.
- **Un CubeSat es un satélite hecho de cubos de 10 cm.** El nuestro está extendido sobre la mesa para poder
  trabajar en él: un **FlatSat**.

## Parte 1 — Vuélala en el simulador (SIL)

SIL significa *software en el lazo*: el software de vuelo real corre en una computadora simulada.

1. Abre el enlace del simulador que te da tu instructor. No necesitas cuenta.
2. Abre `config.py`. Cambia `CALLSIGN = "CHANGE-ME"` por un nombre inventado para tu nave, como `"HALCON-1"`.
   Nunca uses tu nombre real.
3. Presiona el botón verde de **Play**. Mira la pantalla serial: debes ver `AOS` y luego una línea por segundo.
4. Busca tu nave en **Control de Misión**, en la pantalla grande (o en la pantalla compartida de la videollamada).
5. **Provoca una falla.** Baja la perilla de batería. ¿Qué le pasa a ENERGÍA? ¿Qué hace la nave después de
   5 segundos? Cuando lo arregles, pide a FLIGHT que envíe `NOMINAL`.

## Parte 2 — Arma el FlatSat (HIL)

HIL significa *hardware en el lazo*: el mismo software de vuelo ahora corre en una computadora real con sensores reales.

| Paso | Conecta | A |
| --- | --- | --- |
| 1 | Cable rojo del pin 36 del Pico (3V3) | el riel + |
| 2 | Cable negro del pin 38 del Pico (GND) | el riel − |
| 3 | IMU (sensor de movimiento) SDA / SCL | pines 6 / 7 del Pico |
| 4 | DHT22 (temperatura) datos | pin 20 del Pico |
| 5 | Sensor de luz (sol) AO | pin 31 del Pico |
| 6 | Pata de en medio de la perilla de batería | pin 34 del Pico |
| 7 | LED verde (con 220 Ω) / LED rojo (con 220 Ω) | pines 19 / 17 del Pico |

Cada sensor también recibe + y − de los rieles. **Pide a tu instructor que revise tus conexiones antes de conectar el USB.**

## Parte 3 — Revisión de salud

Cuando FLIGHT llame a tu posición, responde así:

> "FLIGHT, ENERGÍA. Batería cuatro punto ocho volts, VERDE."

Luego prueba esto, una cosa a la vez, y reporta qué cambió:

- **Eclipse:** tapa el sensor de luz con la mano.
- **Giro:** levanta la tarjeta y gírala rápido.
- **Falla de sensor:** tu instructor desconecta el cable de datos del DHT22.

Al final, FLIGHT hace el **sondeo GO / NO-GO**. Si todas las posiciones dicen GO, tu nave pasó.

## Palabras de control de misión

| Palabra | Significado |
| --- | --- |
| Telemetría | Números que la nave manda hacia abajo |
| Comando | Una instrucción que mandamos hacia arriba |
| AOS / LOS | Adquisición de señal / pérdida de señal |
| Modo SEGURO (SAFE) | La nave se protege y espera órdenes |
| GO / NO-GO | Listo / no listo |
