# Requerimiento 01-Pac-Man LAN

## Arquitectura
1. Debe ser cliente servidor, donde el servidor es el encargado de manejar la partida y los clientes son los jugadores que se conectan a la partida.
2. Los jugadores clientes deben poder conectarse a la partida mediante una IP y un puerto utilizando TCP la red LAN.
3. Separe la lógica actual por cliente y servidor, de tal manera que el cliente solo se encargue de la interfaz y el servidor de la lógica del juego.
4. Características implementadas

| Característica | Implementación |
| -------------- | -------------- |
|Jugadores|	Hasta 5|
|Servidor central|	Sí|
|Laberinto compartido|	Sí|
|Puntuación individual|	Sí|
|Fantasmas|	Sí|
|Vidas por jugador|	3|
|Comunicación LAN|	TCP|
|Interfaz gráfica|	Pygame|

## Sonidos
1. Se deben implementar sonidos para los siguientes eventos:

|Evento|Sonido|
|------|------|
|Inicio de partida|pacman-inicio-partida.mp3|
|Pacman come fantasmas|pacman-come-fantasma.mp3|
|Pacman come bolitas|pacman-come-bolitas.mp3|
|Fantasma come bolitas|fantasma-come-bolitas.mp3|
|Fin de partida|pacman-fin-partida.mp3|

## Reglas generales
1. En el juego hay 5 jugadores, 1 PacMan y hasta 4 fantasmas.
2. ⁠Los 5 jugadores tienen que conseguir puntos recolectando bolitas.
3. Quien obtenga más puntos al final de la partida será el ganador. 
4. ⁠El rol PacMan puede comer a los fantasmas.
5. ⁠El rol fantasma no puede comer al PacMan.
6. El rol fantasma tiene que evitar ser comido por el PacMan.
7. ⁠Para todos los roles, por cada bolita recolectada se asigna 50 puntos
8. Para el rol fantasma cada 5 segundos con vida se añaden 20 puntos.  
9. Para el rol fantasma que logre sobrevivir al PacMan obtiene 200 puntos extras.

## Reglas de asignación

En la primera ronda se sortea uno de los cinco puestos como Pac-Man. En cada ronda siguiente, el rol avanza al puesto siguiente y recorre los cinco puestos; así, cada puesto es Pac-Man una vez en las cinco rondas. Si el puesto corresponde a una IA, la IA controla a Pac-Man; los otros cuatro puestos son fantasmas.

|Jugadores conectados |	Pac-Man	| Fantasmas Jugador | Fantasmas IA |
|---------------------|---------|-------------------|--------------|
|1	|Sorteo inicial; luego rotación	|0-1  |3-4 |
|2	|Sorteo inicial; luego rotación	|1-2  |2-3 |
|3	|Sorteo inicial; luego rotación	|2-3  |1-2 |
|4	|Sorteo inicial; luego rotación	|3-4  |0-1 |
|5	|Sorteo inicial; luego rotación	|4  |0 |

