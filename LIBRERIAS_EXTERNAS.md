# Librerías externas utilizadas

La aplicación importa directamente una librería externa:

| Nombre | Uso en el programa |
|---|---|
| [pygame-ce](https://pypi.org/project/pygame-ce/) (se importa como `pygame`) | Proporciona la ventana y los gráficos del juego, el manejo de teclado y eventos, el reloj y temporizadores, y la reproducción de efectos de sonido y música. |

La dependencia está declarada en `requirements.txt` como `pygame-ce>=2.5.0,<3.0`.

Los módulos `json`, `math`, `socket`, `sys`, `threading`, `os`, `random` y `collections` también se importan en `pacman_pygame.py`, pero pertenecen a la biblioteca estándar de Python; no son dependencias externas.
