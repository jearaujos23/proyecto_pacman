# Pac-Man multijugador competitivo

Proyecto integrador de **Lógica de Programación** · UIDE · Fase 3: Entorno de trabajo

- **Docente:** Harry Carpio
- **Paralelo:** C
- **Integrantes:** Joshua Garzón, Eduardo Araujo

## El juego

Pac-Man competitivo en red LAN con arquitectura cliente-servidor. Pueden conectarse hasta cuatro clientes para jugar con el anfitrión; los lugares faltantes se completan con IA. En cada ronda se sortea cuál de los cinco participantes será Pac-Man, así que también puede ser una IA. Si Pac-Man es IA, persigue a los fantasmas y recoge las bolitas que encuentra en su camino. Todos comienzan con tres vidas. Al tocar a Pac-Man, cada fantasma pierde una vida y reaparece mientras conserve vidas; Pac-Man no pierde vidas. Las bolitas dan 50 puntos, los fantasmas vivos reciben 20 puntos cada cinco segundos y los que sobrevivan hasta el final reciben 200 puntos extra. Gana quien acumule más puntos.

Cada ronda termina cuando Pac-Man elimina todos los fantasmas o al cumplirse 300 segundos. Se juegan 5 rondas: entre rondas el tablero se reinicia automáticamente después de 3 segundos y los puntos se conservan. Al terminar la quinta ronda, gana quien tenga más puntos acumulados. Para crear una sala, inicia el juego y pulsa `H`; los clientes se conectan con `J` usando la IP del anfitrión. El anfitrión pulsa `ESPACIO` para iniciar la partida.

## Estructura del repositorio

```
ProyectoJuego/
├── juego.py         ← punto de entrada: menú que se repite hasta «Salir» (parte de DF1)
├── game_logic.py    ← validación de la jugada (DF2) y fin de la ronda / partida (DF3)
├── server.py        ← servidor, Jugador 1 (por ahora, un comentario)
├── client.py        ← cliente, Jugadores 2 a 5 (por ahora, un comentario)
├── diseno/          ← diagramas .rap de la Fase 2
├── LICENSE
└── README.md
```

## Cómo ejecutarlo

Requiere Python 3 y las dependencias de `requirements.txt`.

```
python -m pip install -r requirements.txt
python pacman_pygame.py
```

**Pruebas rápidas** (lo que se escribe en cada pregunta):

| Programa | Qué probar | Qué se espera |
|---|---|---|
| `juego.py` | `5` | «Opcion invalida: use 1 o 2» y vuelve a pedir la opción |
| `juego.py` | `1` y luego `2` | Mensaje de «Jugar» y después «Salir» |
| `game_logic.py` (DF2) | Jugador `1`, dirección `9` | «Error de formato: direccion invalida» y vuelve a pedir la jugada |
| `game_logic.py` (DF2) | Jugador `1`, dirección `1` | «Movimiento bloqueado: pared» (la pared está en 12,9) y vuelve a pedir la jugada |
| `game_logic.py` (DF2) | Jugador `1`, dirección `4` | «Movimiento aceptado» y posición resultante 13, 10 |
| `game_logic.py` (DF3) | Ronda `3`, `150` s, `2` capturados | «La ronda continua» |
| `game_logic.py` (DF3) | Ronda `3`, `0` s, `2` capturados | «FIN: se cumplieron los 300 segundos» y pasa a la ronda 4 |
| `game_logic.py` (DF3) | Ronda `5`, `0` s, `4` capturados y puntos `10 20 30 5 0` | «GANADOR: JUGADOR 3» con 30 puntos |
| `game_logic.py` (DF3) | Ronda `5`, `0` s, `4` capturados y puntos `10 20 20 5 0` | «EMPATE en primer lugar: desempate pendiente» |

## Del diagrama de la Fase 2 al código

| Diagrama de la Fase 2 | Archivo y líneas | Qué cambió |
|---|---|---|
| DF1 · Menú «1 Jugar / 2 Salir» (RF-01) | `juego.py`, líneas 13–32 | El `Loop` de RAPTOR pasó a un `while`. El `GET menu` es `input()`. Se lee texto, así que cualquier cosa distinta de 1 y 2 («5», «x») muestra «Opcion invalida: use 1 o 2». La opción «Jugar» solo muestra un mensaje; la partida completa va en la Fase 4. |
| DF2 · Validación de la jugada (RF-04, RF-05, RF-06) | `game_logic.py`, líneas 32–79 | Los `GET` pasaron a `input()` con una función que detecta si lo escrito no es un número (se trata como entrada inválida). Los `Selection` anidados pasaron a `if`. El estado de ejemplo (x = 12, y = 10, pared en 12,9, laberinto 25x21) se asigna al inicio de la función, como en RAPTOR. |
| DF3 · Fin de ronda, rotación y ganador (RF-07 a RF-11) | `game_logic.py`, líneas 85–171 | Los `GET` pasaron a `input()` con validación de rangos. Los `PUT` que mostraban el número en otra línea (ronda, jugador, ganador, total) siguen igual. Se mantienen las variables sueltas `p1` a `p5`, sin listas, como en el diagrama. |

## Video explicativo

[Pegar aquí el enlace del video]

## Licencia

Este proyecto se publica bajo la licencia **MIT** (archivo `LICENSE`).

## Créditos y declaración de autoría

- **Autoría:** el diseño del juego, los requisitos y los diagramas RAPTOR de las Fases 1 y 2 son del equipo. El código de las Fases 3 en adelante se basa en esos diagramas.
- **Código de terceros:** ninguno. Solo se usa la biblioteca estándar de Python.
- **Librerías:** pygame-ce (ver `requirements.txt`).
- **Recursos de audio:** archivos MP3 en `sonidos/`.
- **Herramientas de IA:** se usó **Claude (Anthropic)** para traducir los diagramas DF1, DF2 y DF3 a Python, redactar este README y preparar el archivo de licencia. El equipo revisó el código contra los diagramas de la Fase 2 y lo probó con las jugadas de la tabla «Pruebas rápidas».
