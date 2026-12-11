# Pac-Man multijugador competitivo

Proyecto integrador de **Lógica de Programación** · UIDE · Fase 3: Entorno de trabajo

- **Docente:** Harry Carpio
- **Paralelo:** C
- **Integrantes:** Joshua Garzón, Eduardo Araujo

## El juego

Pac-Man competitivo en red LAN con arquitectura cliente-servidor. Pueden conectarse hasta cuatro clientes para jugar con el anfitrión; los lugares faltantes se completan con IA. En la primera ronda se sortea cuál de los cinco puestos será Pac-Man, y en cada ronda siguiente el rol avanza al puesto siguiente, de modo que todos los puestos son Pac-Man una vez durante las cinco rondas. Si el puesto corresponde a una IA, esta persigue a los fantasmas y recoge las bolitas que encuentra en su camino. Todos comienzan con tres vidas. Al tocar a Pac-Man, cada fantasma pierde una vida y reaparece mientras conserve vidas; Pac-Man no pierde vidas. Las bolitas dan 50 puntos, los fantasmas vivos reciben 20 puntos cada cinco segundos y los que sobrevivan hasta el final reciben 200 puntos extra. Gana quien acumule más puntos.

Cada ronda termina cuando Pac-Man elimina todos los fantasmas o al cumplirse 300 segundos. Se juegan 5 rondas: entre rondas el tablero se reinicia automáticamente después de 3 segundos y los puntos se conservan. Al terminar la quinta ronda, gana quien tenga más puntos acumulados; pulsa `M` para volver al menú y crear otra partida con `H` o unirte con `J`. Para crear una sala, inicia el juego y pulsa `H`; los clientes se conectan con `J` usando la IP del anfitrión. El anfitrión pulsa `ESPACIO` para iniciar la partida.

## Estructura del repositorio

```text
proyecto_pacman/
├── 01_pacman_lan.md       # Requerimientos iniciales del juego
├── 02_pacman_lan.md       # Requerimientos adicionales
├── LIBRERIAS_EXTERNAS.md  # Librerías externas utilizadas y su función
├── PRIVACIDAD_Y_SEGURIDAD.md # Datos intercambiados y consideraciones de seguridad
├── DOCUMENTO_DE_PRUEBAS.md # Plan, resultados y manejo de errores
├── pacman_pygame.py       # Código fuente del juego
├── requirements.txt       # Dependencias para ejecutar desde Python o compilar
├── buid_exe.bat           # Instala dependencias y genera el ejecutable
├── pacman.spec            # Configuración de compilación de PyInstaller
├── sonidos/               # Efectos de sonido del juego
├── build/                 # Archivos temporales generados al compilar
├── dist/
│   └── pacman/
│       ├── pacman.exe     # Ejecutable del juego
│       └── _internal/     # Bibliotecas, recursos y dependencias del ejecutable
├── LICENSE
└── README.md
```

`build/` y `dist/` son directorios generados durante la compilación. El paquete de `dist/pacman/` se construye en modo carpeta (`onedir`), por lo que `pacman.exe` debe permanecer junto a `_internal/` y el resto de los archivos de esa carpeta.

## Cómo ejecutar el juego

En Windows, desde la raíz del repositorio, ejecuta:

```powershell
.\dist\pacman\pacman.exe
```

También puedes abrir `dist\pacman\pacman.exe` desde el Explorador de archivos. Para distribuir o mover el juego, copia la carpeta completa `dist\pacman\`; no copies únicamente el ejecutable.

## Compilar el ejecutable

Si necesitas regenerar el paquete, ejecuta `buid_exe.bat` desde el Explorador de archivos o desde una terminal de Windows. El script instala las dependencias de `requirements.txt` y PyInstaller, y genera el paquete en `dist\pacman\`.

Para ejecutar el código fuente directamente en lugar del ejecutable:

```powershell
py -m pip install -r requirements.txt
py pacman_pygame.py
```

## Licencia

Este proyecto se publica bajo la licencia **MIT** (archivo `LICENSE`).

## Créditos y declaración de autoría

- **Autoría:** el diseño del juego, los requisitos y los diagramas RAPTOR de las Fases 1 y 2 son del equipo. El código de las Fases 3 en adelante se basa en esos diagramas.
- **Bibliotecas de terceros:** pygame-ce; sus dependencias se especifican en `requirements.txt`.
- **Recursos de audio:** archivos MP3 en `sonidos/`.
- **Herramientas de IA:** se usó **Claude (Anthropic)** para traducir los diagramas DF1, DF2 y DF3 a Python, redactar este README y preparar el archivo de licencia. El equipo revisó el código contra los diagramas de la Fase 2.

Video link:
https://1drv.ms/v/c/bd781ab2418f6cef/IQBEUY04ah_5RLc9E0CuYbKRAbma0jXrKv2aTDx2efIAcgU?e=omnLeM
