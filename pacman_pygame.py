import json
import math
import socket
import sys
import threading
import os
import random
from collections import deque

import pygame

pygame.init()
pygame.mixer.init()

def cargar_sonido(nombre_base):
    for ext in (".wav", ".mp3", ".ogg"):
        ruta = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "sonidos",
            nombre_base + ext,
        )
        if os.path.exists(ruta):
            return pygame.mixer.Sound(ruta)
    return None

SONIDOS = {
    "pacman-inicio-partida": cargar_sonido("pacman-inicio-partida"),
    "pacman-come-bolitas": cargar_sonido("pacman-come-bolitas"),
    "pacman-come-cereza": cargar_sonido("pacman-come-cereza"),
    "pacman-come-fantasma": cargar_sonido("pacman-come-fantasma"),
    "fantasma-come-bolitas": cargar_sonido("fantasma-come-bolitas"),
    "pacman-fin-partida": cargar_sonido("pacman-fin-partida")
}
ultimo_sonido = {}

TAM = 28
COLUMNAS = 25
FILAS = 21
ANCHO = COLUMNAS * TAM
ALTO = FILAS * TAM + 145
PUERTO = 50505
MAX_JUGADORES = 5
TOTAL_RONDAS = 5
DEMORA_ENTRE_RONDAS_MS = 3000

pantalla = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("PAC-MAN LAN")
reloj = pygame.time.Clock()
FUENTE = pygame.font.SysFont("Arial", 19, bold=True)
FUENTE_PEQUENA = pygame.font.SysFont("Arial", 15)
FUENTE_GRANDE = pygame.font.SysFont("Arial", 42, bold=True)

NEGRO = (5, 5, 20)
AZUL = (20, 70, 220)
AZUL_CLARO = (65, 155, 255)
AMARILLO = (255, 225, 0)
BLANCO = (255, 255, 255)
ROJO = (255, 40, 60)
ROSA = (255, 120, 190)
CIAN = (0, 230, 255)
NARANJA = (255, 155, 30)
COLORES = [ROJO, ROSA, CIAN, NARANJA]


def crear_laberinto():
    mapa = [[0 for _ in range(COLUMNAS)] for _ in range(FILAS)]
    for x in range(COLUMNAS):
        mapa[0][x] = mapa[FILAS - 1][x] = 1
    for y in range(FILAS):
        mapa[y][0] = mapa[y][COLUMNAS - 1] = 1
    for y in range(2, FILAS - 1, 2):
        for x in range(1, COLUMNAS - 1):
            mapa[y][x] = 1
        huecos = [3 + (y * 2) % 7, 12 + (y // 2) % 5, 21 - (y // 2) % 4]
        for x in huecos:
            if 1 <= x < COLUMNAS - 1:
                mapa[y][x] = 0
    return mapa


mapa = crear_laberinto()
POSICIONES_INICIALES = [[1, 1], [12, 9], [11, 9], [13, 9], [12, 11]]
POS_PACMAN = [1, 1]
POS_FANTASMAS = [[12, 9], [11, 9], [13, 9], [12, 11]]


def posiciones_iniciales(pacman_id):
    posiciones = [[0, 0] for _ in range(MAX_JUGADORES)]
    posiciones[pacman_id] = POS_PACMAN[:]
    idx_fantasma = 0
    for player_id in range(MAX_JUGADORES):
        if player_id != pacman_id:
            posiciones[player_id] = POS_FANTASMAS[idx_fantasma][:]
            idx_fantasma += 1
    return posiciones


DIRECCIONES = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}


def centro(x, y):
    return x * TAM + TAM // 2, y * TAM + TAM // 2


def crear_puntos():
    especiales = {(1, 19), (23, 1), (23, 19), (1, 17)}
    normales = {
        (x, y)
        for y in range(FILAS)
        for x in range(COLUMNAS)
        if mapa[y][x] == 0 and (x, y) != (1, 1) and (x, y) not in especiales
    }
    return normales, especiales


def nuevo_estado(pacman_id=0):
    normales, especiales = crear_puntos()
    return {
        "phase": "lobby",
        "started_at": 0,
        "remaining_seconds": 300,
        "player_count": 1,
        "positions": posiciones_iniciales(pacman_id),
        "alive": [True] * MAX_JUGADORES,
        "scores": [0] * MAX_JUGADORES,
        "lives": [3] * MAX_JUGADORES,
        "ghost_lives": [3] * MAX_JUGADORES,
        "ai_players": [False] + [True] * (MAX_JUGADORES - 1),
        "dots": [list(p) for p in normales],
        "super_dots": [list(p) for p in especiales],
        "pacman_id": pacman_id,
        "end_message": "",
        "round": 1,
        "round_finished_at": 0,
        "directions": [[1, 0] for _ in range(MAX_JUGADORES)],
    }
    


STATE = nuevo_estado()
REMOTE_STATE = None
STATE_LOCK = threading.Lock()
NET_ERROR = ""
LOCAL_ID = 0
MODE = ""
listener = None
server_connections = {}
server_lock = threading.Lock()
client_socket = None
client_stream = None
network_threads = []
input_directions = [(0, 0)] * MAX_JUGADORES
objetivos_ia = [None] * MAX_JUGADORES
last_move = [0] * MAX_JUGADORES
survival_clock = [0] * MAX_JUGADORES
sound_event_id = 0
pending_sound_events = []
remote_sound_events = []
last_remote_sound_event = 0
return_to_menu_requested = False
running = True


def valido(x, y):
    return 0 <= x < COLUMNAS and 0 <= y < FILAS and mapa[y][x] == 0


def posicion_reaparicion_fantasma(pacman_id, ghost_id):
    posicion_pacman = tuple(STATE["positions"][pacman_id])
    distancias = {posicion_pacman: 0}
    cola = deque([posicion_pacman])
    while cola:
        x, y = cola.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            siguiente = (x + dx, y + dy)
            if siguiente in distancias or not valido(*siguiente):
                continue
            distancias[siguiente] = distancias[(x, y)] + 1
            cola.append(siguiente)

    posiciones_ocupadas = {
        tuple(STATE["positions"][player_id])
        for player_id in range(MAX_JUGADORES)
        if player_id not in (pacman_id, ghost_id) and STATE["alive"][player_id]
    }
    candidatas = [
        posicion for posicion in distancias
        if posicion != posicion_pacman and posicion not in posiciones_ocupadas
    ]
    if not candidatas:
        candidatas = [
            posicion for posicion in distancias if posicion != posicion_pacman
        ]
    if not candidatas:
        raise RuntimeError("No hay una posición válida para reaparecer")

    distancia_maxima = max(distancias[posicion] for posicion in candidatas)
    posiciones_lejanas = [
        posicion for posicion in candidatas
        if distancias[posicion] == distancia_maxima
    ]
    return list(random.choice(posiciones_lejanas))


def enviar_json(sock, data, lock=None):
    payload = (json.dumps(data, separators=(",", ":")) + "\n").encode("utf-8")
    if lock:
        with lock:
            sock.sendall(payload)
    else:
        sock.sendall(payload)


def publicar_sonido(nombre):
    global sound_event_id
    sound_event_id += 1
    evento = [sound_event_id, nombre]
    pending_sound_events.append(evento)
    reproducir_sonido(nombre)


def manejar_cliente(sock, player_id):
    global NET_ERROR
    buffer = ""
    try:
        with sock:
            enviar_json(sock, {"type": "welcome", "player_id": player_id})
            while running:
                data = sock.recv(4096)
                if not data:
                    if running and STATE["phase"] != "finished":
                        NET_ERROR = "Un jugador se desconectó de la partida"
                    break
                buffer += data.decode("utf-8")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line:
                        continue
                    message = json.loads(line)
                    direction = message.get("direction")
                    if direction in ([1, 0], [-1, 0], [0, 1], [0, -1]):
                        with server_lock:
                            input_directions[player_id] = tuple(direction)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        with server_lock:
            is_current_connection = server_connections.get(player_id) is sock
        if is_current_connection and STATE["phase"] != "finished":
            NET_ERROR = "Se perdió una conexión: " + str(error)
    finally:
        with server_lock:
            if server_connections.get(player_id) is sock:
                server_connections.pop(player_id, None)


def aceptar_clientes(listener_socket):
    global NET_ERROR
    while running:
        try:
            sock, _ = listener_socket.accept()
            if STATE["phase"] != "lobby":
                enviar_json(sock, {"type": "rejected", "reason": "La partida ya comenzó"})
                sock.close()
                continue
            with server_lock:
                available = [
                    player_id for player_id in range(1, MAX_JUGADORES)
                    if player_id not in server_connections
                ]
                if not available:
                    enviar_json(sock, {"type": "rejected", "reason": "La partida está llena"})
                    sock.close()
                    continue
                player_id = available[0]
                server_connections[player_id] = sock
                if NET_ERROR == "Un jugador se desconectó de la partida":
                    NET_ERROR = ""
            thread = threading.Thread(target=manejar_cliente, args=(sock, player_id), daemon=True)
            network_threads.append(thread)
            thread.start()
        except OSError as error:
            if running and listener is listener_socket:
                NET_ERROR = "No se pudo aceptar la conexión: " + str(error)
            break


def iniciar_anfitrion():
    global listener, MODE, NET_ERROR
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind(("0.0.0.0", PUERTO))
        listener.listen(MAX_JUGADORES - 1)
    except OSError:
        listener.close()
        listener = None
        raise
    MODE = "host"
    thread = threading.Thread(target=aceptar_clientes, args=(listener,), daemon=True)
    network_threads.append(thread)
    thread.start()


def conectar(ip):
    global client_socket, client_stream, LOCAL_ID, MODE, NET_ERROR
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    file = None
    try:
        sock.connect((ip, PUERTO))
        sock.settimeout(None)
        file = sock.makefile("r", encoding="utf-8")
        welcome = json.loads(file.readline())
        if welcome.get("type") == "rejected":
            raise ConnectionError(welcome.get("reason", "El anfitrión rechazó la conexión"))
        if welcome.get("type") != "welcome":
            raise ConnectionError("Respuesta inválida del anfitrión")
    except (OSError, ValueError, ConnectionError):
        if file:
            file.close()
        sock.close()
        raise
    client_socket = sock
    client_stream = file
    LOCAL_ID = welcome["player_id"]
    MODE = "client"
    thread = threading.Thread(target=recibir_estado, args=(file,), daemon=True)
    network_threads.append(thread)
    thread.start()


def recibir_estado(stream):
    global REMOTE_STATE, NET_ERROR, return_to_menu_requested
    try:
        while running:
            line = stream.readline()
            if not line:
                raise ConnectionError("El anfitrión cerró la partida")
            message = json.loads(line)
            if message.get("type") == "state":
                with STATE_LOCK:
                    REMOTE_STATE = message["state"]
                    remote_sound_events.extend(message.get("events", []))
                NET_ERROR = message.get("error", "")
            elif message.get("type") == "return_to_menu":
                return_to_menu_requested = True
                return
    except (OSError, ValueError, json.JSONDecodeError, ConnectionError) as error:
        if running and stream is client_stream:
            NET_ERROR = (
                "El anfitrión cerró la partida"
                if isinstance(error, OSError)
                else str(error)
            )


def obtener_ip_local():
    try:
        candidates = socket.gethostbyname_ex(socket.gethostname())[2]
        for address in candidates:
            if not address.startswith("127."):
                return address
    except OSError:
        pass
    return "consulta la IP de esta PC"


def dibujar_texto(text, y, font=FUENTE, color=BLANCO):
    surface = font.render(text, True, color)
    pantalla.blit(surface, (ANCHO // 2 - surface.get_width() // 2, y))


def es_aviso_salida_partida():
    return NET_ERROR in (
        "Un jugador se desconectó de la partida",
        "El anfitrión cerró la partida",
    ) or NET_ERROR.startswith("Se perdió una conexión:")


def dibujar_opciones_salida():
    if MODE in ("host", "client") and es_aviso_salida_partida():
        dibujar_texto(
            "M - Volver al menú | Q - Salir del juego",
            ALTO // 2 + 82,
            FUENTE_PEQUENA,
            CIAN,
        )


def reproducir_sonido(nombre, cooldown_ms=0):
    sonido = SONIDOS.get(nombre)
    if not sonido:
        return
    ahora = pygame.time.get_ticks()
    if cooldown_ms > 0 and ahora - ultimo_sonido.get(nombre, -cooldown_ms) < cooldown_ms:
        return
    ultimo_sonido[nombre] = ahora
    sonido.play()

musica_menu_activa = False

def actualizar_musica_menu(en_menu):
    global musica_menu_activa
    if en_menu and not musica_menu_activa:
        for ext in (".mp3", ".ogg", ".wav"):
            ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "menu" + ext)
            if os.path.exists(ruta):
                pygame.mixer.music.load(ruta)
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1)
                musica_menu_activa = True
                break
    elif not en_menu:
        pygame.mixer.music.stop()
        musica_menu_activa = False

def dibujar_laberinto():
    for y in range(FILAS):
        for x in range(COLUMNAS):
            if mapa[y][x] == 1:
                rect = pygame.Rect(x * TAM + 2, y * TAM + 2, TAM - 4, TAM - 4)
                pygame.draw.rect(pantalla, AZUL, rect, border_radius=7)
                pygame.draw.rect(pantalla, AZUL_CLARO, rect, 1, border_radius=7)

def dibujar_pacman(px, py, color, direccion=(1, 0), tick_ms=0):
    cx, cy = int(px), int(py)
    radio = 12
    apertura_deg = 5 + 30 * abs(math.sin(tick_ms / 110.0))
    apertura = math.radians(apertura_deg)

    dx, dy = direccion
    if (dx, dy) == (1, 0):
        angulo_base = 0.0
    elif (dx, dy) == (-1, 0):
        angulo_base = math.pi
    elif (dx, dy) == (0, -1):
        angulo_base = -math.pi / 2
    elif (dx, dy) == (0, 1):
        angulo_base = math.pi / 2
    else:
        angulo_base = 0.0

    inicio = angulo_base + apertura
    fin = angulo_base + 2 * math.pi - apertura

    puntos = [(cx, cy)]
    pasos = 18
    for i in range(pasos + 1):
        ang = inicio + (fin - inicio) * (i / pasos)
        puntos.append((cx + radio * math.cos(ang), cy + radio * math.sin(ang)))

    pygame.draw.polygon(pantalla, color, puntos)

def dibujar_fantasma(px, py, color):
    cx, cy = int(px), int(py)
    pygame.draw.circle(pantalla, color, (cx, cy - 1), 10)
    pygame.draw.rect(pantalla, color, (cx - 10, cy - 1, 20, 11))
    for offset in (-7, 0, 7):
        pygame.draw.circle(pantalla, color, (cx + offset, cy + 9), 4)
    pygame.draw.ellipse(pantalla, BLANCO, (cx - 8, cy - 5, 7, 9))
    pygame.draw.ellipse(pantalla, BLANCO, (cx + 1, cy - 5, 7, 9))
    pygame.draw.circle(pantalla, NEGRO, (cx - 5, cy - 1), 2)
    pygame.draw.circle(pantalla, NEGRO, (cx + 4, cy - 1), 2)


def dibujar_partida(state, own_id):
    pantalla.fill(NEGRO)
    dibujar_laberinto()
    for x, y in state["dots"]:
        pygame.draw.circle(pantalla, BLANCO, centro(x, y), 3)
    for x, y in state["super_dots"]:
        pygame.draw.circle(pantalla, AMARILLO, centro(x, y), 6)

    pacman_id = state["pacman_id"]
    for player_id, pos in enumerate(state["positions"]):
        if player_id == pacman_id:
            x, y = centro(*pos)
            color = AMARILLO if player_id == own_id else (255, 245, 120)
            dir_pacman = tuple(state["directions"][pacman_id]) if "directions" in state else (1, 0)
            dibujar_pacman(x, y, color, dir_pacman, pygame.time.get_ticks())
        elif state["alive"][player_id]:
            color = COLORES[(player_id - 1) % len(COLORES)]
            if player_id == own_id:
                color = BLANCO
            dibujar_fantasma(*centro(*pos), color)

    pygame.draw.rect(pantalla, (15, 15, 40), (0, FILAS * TAM, ANCHO, 145))
    own_role = "PAC-MAN" if own_id == pacman_id else "FANTASMA"
    score_line = "   ".join(
        "{}:{}{}".format(
            ("P" + str(i + 1)) if not state["ai_players"][i] else ("IA" + str(i + 1)),
            state["scores"][i],
            " (tú)" if i == own_id else "",
        )
        for i in range(MAX_JUGADORES)
    )
    restante_seg = state.get("remaining_seconds", 300)
    vidas_mostradas = (
        state["lives"][own_id]
        if own_id == pacman_id
        else state.get("ghost_lives", state["lives"])[own_id]
    )
    screen_text = "RONDA: {}/{} | TIEMPO: {}s | TU ROL: {} | Vidas: {}".format(
        state.get("round", 1), TOTAL_RONDAS, restante_seg, own_role,
        vidas_mostradas
    )
    pantalla.blit(FUENTE.render(screen_text, True, AMARILLO), (10, FILAS * TAM + 8))
    pantalla.blit(FUENTE_PEQUENA.render(score_line, True, BLANCO), (10, FILAS * TAM + 39))
    pantalla.blit(
        FUENTE_PEQUENA.render("Flechas/WASD mover | Cada bolita: 50 | Fantasma vivo: +20/5 s", True, CIAN),
        (10, FILAS * TAM + 69),
    )
    pantalla.blit(
        FUENTE_PEQUENA.render("Fantasma que sobreviva hasta el final: +200 | ESC salir", True, BLANCO),
        (10, FILAS * TAM + 94),
    )
    if state["phase"] == "finished" and state.get("round") == TOTAL_RONDAS:
        pantalla.blit(
            FUENTE_PEQUENA.render("M - Volver al menú (H crear partida | J unirse)", True, CIAN),
            (10, FILAS * TAM + 119),
        )
    pygame.display.flip()


def seleccionar_pacman_id(ronda, pacman_anterior):
    if ronda == 1:
        return random.randrange(MAX_JUGADORES)
    return (pacman_anterior + 1) % MAX_JUGADORES


def comenzar_partida(ronda=1):
    global STATE, input_directions, objetivos_ia, last_move, survival_clock
    scores = STATE["scores"][:]
    pacman_anterior = STATE["pacman_id"]
    with server_lock:
        human_ids = {0} | set(server_connections.keys())
    pacman_id = seleccionar_pacman_id(ronda, pacman_anterior)
    STATE = nuevo_estado(pacman_id)
    STATE["scores"] = scores
    STATE["player_count"] = len(human_ids)
    STATE["ai_players"] = [player_id not in human_ids for player_id in range(MAX_JUGADORES)]
    STATE["phase"] = "playing"
    STATE["round"] = ronda
    now = pygame.time.get_ticks()
    STATE["started_at"] = now
    STATE["remaining_seconds"] = 300
    last_move = [now] * MAX_JUGADORES
    survival_clock = [now] * MAX_JUGADORES
    input_directions = [(0, 0)] * MAX_JUGADORES
    objetivos_ia = [None] * MAX_JUGADORES
    STATE["directions"] = [list(d) for d in input_directions]
    publicar_sonido("pacman-inicio-partida")


def terminar_partida(mensaje):
    STATE["phase"] = "finished"
    STATE["round_finished_at"] = pygame.time.get_ticks()
    ronda = STATE["round"]
    if ronda < TOTAL_RONDAS:
        STATE["end_message"] = "RONDA {}/{} COMPLETADA".format(ronda, TOTAL_RONDAS)
    else:
        mejor_puntuacion = max(STATE["scores"])
        ganadores = [
            "IA {}".format(player_id + 1) if STATE["ai_players"][player_id]
            else "Jugador {}".format(player_id + 1)
            for player_id, score in enumerate(STATE["scores"])
            if score == mejor_puntuacion
        ]
        if len(ganadores) == 1:
            resultado = "Ganador: {}".format(ganadores[0])
        else:
            resultado = "Empate: {}".format(", ".join(ganadores))
        STATE["end_message"] = "{} ({} puntos)".format(resultado, mejor_puntuacion)
    STATE["end_reason"] = mensaje
    publicar_sonido("pacman-fin-partida")


def siguiente_paso_ia(inicio, objetivo, destino=None):
    distancias_pacman = {objetivo: 0}
    cola = deque([objetivo])
    while cola:
        x, y = cola.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            siguiente = (x + dx, y + dy)
            if siguiente in distancias_pacman or not valido(*siguiente):
                continue
            distancias_pacman[siguiente] = distancias_pacman[(x, y)] + 1
            cola.append(siguiente)

    distancias = {inicio: 0}
    anteriores = {}
    cola = deque([inicio])
    while cola:
        x, y = cola.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            siguiente = (x + dx, y + dy)
            if (
                siguiente == objetivo
                or siguiente in distancias
                or not valido(*siguiente)
            ):
                continue
            distancias[siguiente] = distancias[(x, y)] + 1
            anteriores[siguiente] = (x, y)
            cola.append(siguiente)

    if (
        destino not in distancias
        or destino == inicio
        or distancias_pacman.get(destino, 0) <= 3
    ):
        destinos_seguros = [
            posicion for posicion in distancias
            if posicion != inicio and posicion in distancias_pacman
        ]
        if not destinos_seguros:
            return (0, 0), None
        destino = max(
            destinos_seguros,
            key=lambda posicion: (
                distancias_pacman[posicion],
                distancias[posicion],
                posicion,
            ),
        )

    siguiente = destino
    while anteriores[siguiente] != inicio:
        siguiente = anteriores[siguiente]
    return (siguiente[0] - inicio[0], siguiente[1] - inicio[1]), destino


def siguiente_paso_hacia_objetivos(inicio, objetivos):
    objetivos = {tuple(posicion) for posicion in objetivos}
    objetivos.discard(inicio)
    distancias = {inicio: 0}
    anteriores = {}
    cola = deque([inicio])
    destino = None

    while cola:
        posicion = cola.popleft()
        if posicion in objetivos:
            destino = posicion
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            siguiente = (posicion[0] + dx, posicion[1] + dy)
            if siguiente in distancias or not valido(*siguiente):
                continue
            distancias[siguiente] = distancias[posicion] + 1
            anteriores[siguiente] = posicion
            cola.append(siguiente)

    if destino is None:
        return (0, 0)
    while anteriores[destino] != inicio:
        destino = anteriores[destino]
    return (destino[0] - inicio[0], destino[1] - inicio[1])


def actualizar_partida():
    global STATE
    now = pygame.time.get_ticks()
    if STATE["phase"] != "playing":
        return

    elapsed_ms = now - STATE["started_at"]
    STATE["remaining_seconds"] = max(0, 300 - elapsed_ms // 1000)
    if elapsed_ms >= 300000:
        pacman_id = STATE["pacman_id"]
        for ghost_id in range(MAX_JUGADORES):
            if ghost_id != pacman_id and STATE["alive"][ghost_id]:
                STATE["scores"][ghost_id] += 200
        terminar_partida("Tiempo agotado: fantasmas vivos +200")
        return

    pacman_id = STATE["pacman_id"]
    with server_lock:
        human_ids = {0} | set(server_connections.keys())
    STATE["player_count"] = len(human_ids)
    STATE["ai_players"] = [player_id not in human_ids for player_id in range(MAX_JUGADORES)]
    posiciones_antes = [tuple(pos) for pos in STATE["positions"]]
    for player_id in range(MAX_JUGADORES):
        if not STATE["alive"][player_id] or now - last_move[player_id] < 115:
            continue
        if (
            player_id != pacman_id
            and STATE["positions"][player_id] == STATE["positions"][pacman_id]
        ):
            continue
        if STATE["ai_players"][player_id]:
            posicion = tuple(STATE["positions"][player_id])
            if player_id == pacman_id:
                fantasmas = [
                    tuple(STATE["positions"][ghost_id])
                    for ghost_id in range(MAX_JUGADORES)
                    if ghost_id != pacman_id and STATE["alive"][ghost_id]
                ]
                objetivos = fantasmas or STATE["dots"] + STATE["super_dots"]
                input_directions[player_id] = siguiente_paso_hacia_objetivos(
                    posicion, objetivos
                )
            elif STATE["ai_players"][pacman_id]:
                input_directions[player_id] = siguiente_paso_hacia_objetivos(
                    posicion, [tuple(STATE["positions"][pacman_id])]
                )
                objetivos_ia[player_id] = None
            else:
                input_directions[player_id], objetivos_ia[player_id] = siguiente_paso_ia(
                    posicion,
                    tuple(STATE["positions"][pacman_id]),
                    objetivos_ia[player_id],
                )
        dx, dy = input_directions[player_id]
        if (dx, dy) != (0, 0):
            STATE["directions"][player_id] = [dx, dy]
        x, y = STATE["positions"][player_id]
        if valido(x + dx, y + dy):
            STATE["positions"][player_id] = [x + dx, y + dy]
        last_move[player_id] = now

    dots = {tuple(p) for p in STATE["dots"]}
    super_dots = {tuple(p) for p in STATE["super_dots"]}
    for player_id, pos in enumerate(STATE["positions"]):
        if not STATE["alive"][player_id]:
            continue
        tile = tuple(pos)
        if tile in dots:
            dots.remove(tile)
            STATE["scores"][player_id] += 50
            nombre_sonido = (
                "pacman-come-bolitas" if player_id == pacman_id
                else "fantasma-come-bolitas"
            )
            publicar_sonido(nombre_sonido)
        if tile in super_dots:
            super_dots.remove(tile)
            STATE["scores"][player_id] += 50
            nombre_sonido = (
                "pacman-come-cereza" if player_id == pacman_id
                else "fantasma-come-bolitas"
            )
            publicar_sonido(nombre_sonido)
    STATE["dots"] = [list(p) for p in dots]
    STATE["super_dots"] = [list(p) for p in super_dots]

    for player_id in range(MAX_JUGADORES):
        if player_id == pacman_id or not STATE["alive"][player_id]:
            continue
        while now - survival_clock[player_id] >= 5000:
            STATE["scores"][player_id] += 20
            survival_clock[player_id] += 5000

    pacman_pos = STATE["positions"][pacman_id]
    for player_id in range(MAX_JUGADORES):
        if player_id == pacman_id or not STATE["alive"][player_id]:
            continue
        pacman_alcanzo_posicion = (
            pacman_pos != posiciones_antes[pacman_id]
            and posiciones_antes[player_id] == pacman_pos
        )
        fantasma_alcanzo_posicion = (
            STATE["positions"][player_id] != posiciones_antes[player_id]
            and posiciones_antes[pacman_id] == STATE["positions"][player_id]
        )
        if (
            STATE["positions"][player_id] == pacman_pos
            or pacman_alcanzo_posicion
            or fantasma_alcanzo_posicion
        ):
            STATE["ghost_lives"][player_id] = max(0, STATE["ghost_lives"][player_id] - 1)
            STATE["lives"][player_id] = STATE["ghost_lives"][player_id]
            if STATE["ghost_lives"][player_id] > 0:
                STATE["positions"][player_id] = posicion_reaparicion_fantasma(
                    pacman_id, player_id
                )
                STATE["directions"][player_id] = [1, 0]
                input_directions[player_id] = (0, 0)
                objetivos_ia[player_id] = None
                survival_clock[player_id] = now
            else:
                STATE["alive"][player_id] = False
            publicar_sonido("pacman-come-fantasma")

    ghosts_alive = [
        player_id for player_id in range(MAX_JUGADORES)
        if player_id != pacman_id and STATE["alive"][player_id]
    ]
    if not ghosts_alive:
        terminar_partida("Pac-Man eliminó a todos los fantasmas")


def enviar_estado():
    global NET_ERROR
    state_copy = json.loads(json.dumps(STATE))
    with server_lock:
        connections = list(server_connections.values())
    events = pending_sound_events[:]
    pending_sound_events.clear()
    for sock in connections:
        try:
            enviar_json(
                sock,
                {"type": "state", "state": state_copy, "error": NET_ERROR, "events": events},
            )
        except OSError as error:
            NET_ERROR = "Error enviando estado: " + str(error)


def reproducir_eventos_remotos():
    global last_remote_sound_event
    with STATE_LOCK:
        events = remote_sound_events[:]
        remote_sound_events.clear()
    for event_id, nombre in events:
        if event_id > last_remote_sound_event:
            reproducir_sonido(nombre)
            last_remote_sound_event = event_id


def iniciar_interfaz():
    global running, MODE, LOCAL_ID, NET_ERROR, REMOTE_STATE, STATE
    pantalla.fill(NEGRO)
    dibujar_texto("PAC-MAN LAN", 125, FUENTE_GRANDE, AMARILLO)
    dibujar_texto("H - Crear partida (anfitrión)", 235)
    dibujar_texto("J - Unirse a una partida por IP", 275)
    dibujar_texto("La partida admite de 1 a 5 jugadores", 325, FUENTE_PEQUENA, CIAN)
    pygame.display.flip()
    mode = "menu"
    ip_text = ""
    notice = ""

    while running and not MODE:
        reloj.tick(30)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if mode == "menu" and event.key == pygame.K_h:
                    try:
                        iniciar_anfitrion()
                        mode = "lobby"
                    except OSError as error:
                        notice = "No se pudo iniciar el anfitrión: " + str(error)
                elif mode == "menu" and event.key == pygame.K_j:
                    mode = "join"
                    pygame.key.start_text_input()
                elif mode == "join":
                    if event.key == pygame.K_ESCAPE:
                        pygame.key.stop_text_input()
                        mode = "menu"
                    elif event.key == pygame.K_BACKSPACE:
                        ip_text = ip_text[:-1]
                    elif event.key == pygame.K_RETURN and ip_text.strip():
                        try:
                            conectar(ip_text.strip())
                            pygame.key.stop_text_input()
                        except (OSError, ValueError, ConnectionError) as error:
                            notice = "No se pudo conectar: " + str(error)
                elif event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.TEXTINPUT and mode == "join":
                ip_text += "".join(c for c in event.text if c.isdigit() or c == ".")

        pantalla.fill(NEGRO)
        en_pantalla_menu = STATE.get("phase") != "playing"
        actualizar_musica_menu(en_pantalla_menu)
        if MODE == "host":
            with server_lock:
                count = len(server_connections) + 1
            STATE["player_count"] = count
            dibujar_texto("SALA LAN - ANFITRIÓN", 130, FUENTE_GRANDE, AMARILLO)
            dibujar_texto("Conéctate desde las otras PCs a esta IP:", 225)
            dibujar_texto("{}  Puerto {}".format(obtener_ip_local(), PUERTO), 265, FUENTE, CIAN)
            dibujar_texto("Jugadores conectados: {}/5".format(count), 330)
            dibujar_texto("Pulsa ESPACIO para iniciar | ESC para salir", 375, FUENTE_PEQUENA)
        elif MODE == "client":
            with STATE_LOCK:
                state = REMOTE_STATE
            count = state["player_count"] if state else 1
            dibujar_texto("SALA LAN - CLIENTE", 150, FUENTE_GRANDE, AMARILLO)
            dibujar_texto("Conectado como jugador {}".format(LOCAL_ID + 1), 245)
            dibujar_texto("Jugadores conectados: {}/5".format(count), 300)
            dibujar_texto("Esperando a que el anfitrión inicie...", 345, FUENTE_PEQUENA)
        elif mode == "join":
            dibujar_texto("UNIRSE A PARTIDA", 150, FUENTE_GRANDE, AMARILLO)
            dibujar_texto("Escribe la IP del anfitrión y pulsa ENTER", 235)
            dibujar_texto(ip_text or "_", 280, FUENTE, CIAN)
            dibujar_texto("ESC para volver", 330, FUENTE_PEQUENA)
        else:
            dibujar_texto("PAC-MAN LAN", 125, FUENTE_GRANDE, AMARILLO)
            dibujar_texto("H - Crear partida (anfitrión)", 235)
            dibujar_texto("J - Unirse a una partida por IP", 275)
            dibujar_texto("De 1 a 5 jugadores; fantasmas restantes controlados por IA", 325, FUENTE_PEQUENA, CIAN)
        if notice or NET_ERROR:
            dibujar_texto(notice or NET_ERROR, 420, FUENTE_PEQUENA, ROJO)
        pygame.display.flip()


def volver_al_menu():
    global MODE, LOCAL_ID, NET_ERROR, REMOTE_STATE, STATE
    global listener, client_socket, client_stream, return_to_menu_requested

    if MODE == "host":
        with server_lock:
            connections = list(server_connections.values())
        for connection in connections:
            try:
                enviar_json(connection, {"type": "return_to_menu"})
            except OSError:
                pass

    MODE = ""
    old_listener = listener
    listener = None
    if old_listener:
        old_listener.close()

    old_stream = client_stream
    client_stream = None
    if old_stream:
        old_stream.close()
    old_client_socket = client_socket
    client_socket = None
    if old_client_socket:
        try:
            old_client_socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        old_client_socket.close()

    with server_lock:
        connections = list(server_connections.values())
        server_connections.clear()
    for connection in connections:
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()

    LOCAL_ID = 0
    NET_ERROR = ""
    return_to_menu_requested = False
    STATE = nuevo_estado()
    with STATE_LOCK:
        REMOTE_STATE = None
        remote_sound_events.clear()
    pending_sound_events.clear()
    iniciar_interfaz()


iniciar_interfaz()

last_broadcast = 0
while running:
    reloj.tick(60)
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT or (
            evento.type == pygame.KEYDOWN
            and (
                evento.key == pygame.K_ESCAPE
                or (evento.key == pygame.K_q and es_aviso_salida_partida())
            )
        ):
            running = False
        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_m
            and MODE in ("host", "client")
            and es_aviso_salida_partida()
        ):
            volver_al_menu()
        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_m
            and MODE == "host"
            and STATE["phase"] == "finished"
            and STATE["round"] == TOTAL_RONDAS
        ):
            volver_al_menu()
        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_m
            and MODE == "client"
        ):
            with STATE_LOCK:
                client_state = REMOTE_STATE
            if (
                client_state
                and client_state["phase"] == "finished"
                and client_state["round"] == TOTAL_RONDAS
            ):
                volver_al_menu()
        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_SPACE
            and MODE == "host"
            and STATE["phase"] == "lobby"
        ):
            comenzar_partida()
        elif evento.type == pygame.KEYDOWN and evento.key in DIRECCIONES:
            direction = DIRECCIONES[evento.key]
            if MODE == "host":
                input_directions[0] = direction
            elif MODE == "client" and client_socket:
                try:
                    enviar_json(client_socket, {"direction": list(direction)})
                except OSError as error:
                    NET_ERROR = "No se pudo enviar el movimiento: " + str(error)

    if return_to_menu_requested:
        volver_al_menu()

    if MODE == "host":
        with server_lock:
            count = len(server_connections) + 1
        STATE["player_count"] = count
        if STATE["phase"] == "playing":
            actualizar_partida()
        elif (
            STATE["phase"] == "finished"
            and STATE["round"] < TOTAL_RONDAS
            and pygame.time.get_ticks() - STATE["round_finished_at"] >= DEMORA_ENTRE_RONDAS_MS
        ):
            comenzar_partida(STATE["round"] + 1)
        if pygame.time.get_ticks() - last_broadcast >= 66:
            enviar_estado()
            last_broadcast = pygame.time.get_ticks()
        if STATE["phase"] in ("playing", "finished"):
            dibujar_partida(STATE, 0)
            if STATE["phase"] == "finished":
                overlay = FUENTE.render(STATE["end_message"], True, AMARILLO)
                pantalla.blit(overlay, (ANCHO // 2 - overlay.get_width() // 2, ALTO // 2 - 20))
                reason = FUENTE_PEQUENA.render(STATE["end_reason"], True, BLANCO)
                pantalla.blit(reason, (ANCHO // 2 - reason.get_width() // 2, ALTO // 2 + 18))
            if NET_ERROR:
                overlay = FUENTE.render(NET_ERROR, True, ROJO)
                pantalla.blit(overlay, (ANCHO // 2 - overlay.get_width() // 2, ALTO // 2 + 48))
            dibujar_opciones_salida()
            pygame.display.flip()
        else:
            pantalla.fill(NEGRO)
            dibujar_texto("SALA LAN - ANFITRIÓN", 130, FUENTE_GRANDE, AMARILLO)
            dibujar_texto("IP: {}  |  Puerto: {}".format(obtener_ip_local(), PUERTO), 235, FUENTE, CIAN)
            dibujar_texto("Jugadores conectados: {}/5".format(count), 295)
            dibujar_texto("ESPACIO inicia la partida | Fantasmas faltantes: IA", 345, FUENTE_PEQUENA)
            if NET_ERROR:
                dibujar_texto(NET_ERROR, 400, FUENTE_PEQUENA, ROJO)
            dibujar_opciones_salida()
            pygame.display.flip()
    elif MODE == "client":
        reproducir_eventos_remotos()
        with STATE_LOCK:
            state = REMOTE_STATE
        if state and state["phase"] in ("playing", "finished"):
            dibujar_partida(state, LOCAL_ID)
            if state["phase"] == "finished":
                overlay = FUENTE.render(state["end_message"], True, AMARILLO)
                pantalla.blit(overlay, (ANCHO // 2 - overlay.get_width() // 2, ALTO // 2 - 20))
                reason = FUENTE_PEQUENA.render(state["end_reason"], True, BLANCO)
                pantalla.blit(reason, (ANCHO // 2 - reason.get_width() // 2, ALTO // 2 + 18))
            if NET_ERROR:
                overlay = FUENTE.render(NET_ERROR, True, ROJO)
                pantalla.blit(overlay, (ANCHO // 2 - overlay.get_width() // 2, ALTO // 2 + 48))
            dibujar_opciones_salida()
            pygame.display.flip()
        else:
            pantalla.fill(NEGRO)
            count = state["player_count"] if state else 1
            dibujar_texto("SALA LAN - CLIENTE", 150, FUENTE_GRANDE, AMARILLO)
            dibujar_texto("Conectado como jugador {}".format(LOCAL_ID + 1), 245)
            dibujar_texto("Jugadores conectados: {}/5".format(count), 300)
            dibujar_texto("Esperando a que el anfitrión inicie...", 345, FUENTE_PEQUENA)
            if NET_ERROR:
                dibujar_texto(NET_ERROR, 400, FUENTE_PEQUENA, ROJO)
            dibujar_opciones_salida()
            pygame.display.flip()

if listener:
    listener.close()
if client_socket:
    client_socket.close()
if client_stream:
    client_stream.close()
with server_lock:
    for connection in server_connections.values():
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()
pygame.quit()
sys.exit()
