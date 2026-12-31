import time
from pathlib import Path

import cv2
import mediapipe as mp

import pyautogui

import ctypes
import tkinter as tk

RUTA_MODELO = Path(__file__).parent / "face_landmarker.task"
INDICE_NARIZ = 1
TECLA_ESC = 27
VERDE = (0, 255, 0)
VENTANA = "Control con la cabeza"

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0

ZONA_X_MIN, ZONA_X_MAX = 0.430, 0.570
ZONA_Y_MIN, ZONA_Y_MAX = 0.580, 0.720
ALFA = 0.35         # suavizado: entre 0 (no se mueve) y 1 (sin suavizar)
MARGEN = 2           # píxeles que nos alejamos del borde de la pantalla
ROJO = (0, 0, 255)   # OpenCV usa el orden BGR

ZONA_MUERTA_PX = 8     # cambios menores a esto se ignoran
TIEMPO_DWELL = 1.5     # segundos quieto para hacer clic
RADIO_DWELL_PX = 45    # tolerancia alrededor del ancla
COOLDOWN_CLIC = 1.5    # segundos de descanso después del clic
DURACION_AVISO = 0.4   # segundos que se ve "CLIC!"
AMARILLO = (0, 255, 255)

RADIO_OVERLAY = 22
GROSOR_OVERLAY = 5
LADO_OVERLAY = 2 * (RADIO_OVERLAY + GROSOR_OVERLAY)
COLOR_INVISIBLE = "magenta"
VERDE_TK = "#00FF00"   # tkinter no usa BGR

ZONA_MUERTA_PX = 8
DISTANCIA_FINA = 40    # píxeles
ALFA_FINO = 0.12
ANCHO_VISTA, ALTO_VISTA = 320, 240

TECLA_PAUSA = 0xA3   # Ctrl derecho

ARRIBA_DESDE_PX = 250  # distancia desde el borde superior
ARRIBA_HASTA_PX = 325
ABAJO_DESDE_PX = 75   # distancia desde el borde inferior
ABAJO_HASTA_PX = 150
VELOCIDAD_SCROLL = 120   # un "diente" de rueda en Windows
INTERVALO_SCROLL = 0.25  # segundos entre scrolls

def abrir_camara():
    camara = cv2.VideoCapture(0)
    if not camara.isOpened():
        raise RuntimeError("No se pudo abrir la webcam")
    return camara


def crear_detector():
    opciones = mp.tasks.vision.FaceLandmarkerOptions(
        # Leemos los bytes para evitar problemas con tildes en las rutas
        base_options=mp.tasks.BaseOptions(model_asset_buffer=RUTA_MODELO.read_bytes()),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_faces=1,
    )
    return mp.tasks.vision.FaceLandmarker.create_from_options(opciones)

def leer_cuadro_espejo(camara):
    ok, cuadro = camara.read()
    if not ok:
        return None
    return cv2.flip(cuadro, 1)  # 1 = voltear horizontalmente

def detectar_nariz(detector, cuadro):
    rgb = cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB)
    imagen = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    tiempo_ms = int(time.monotonic() * 1000)
    resultado = detector.detect_for_video(imagen, tiempo_ms)

    if not resultado.face_landmarks:
        return None  # no hay ninguna cara
    return resultado.face_landmarks[0][INDICE_NARIZ]

def a_pixeles(punto, cuadro):
    alto, ancho = cuadro.shape[:2]
    return int(punto.x * ancho), int(punto.y * alto)

def escribir_texto(cuadro, texto, y=30, color=VERDE):
    fuente = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(cuadro, texto, (10, y), fuente, 0.55, (0, 0, 0), 4)  # borde
    cv2.putText(cuadro, texto, (10, y), fuente, 0.55, color, 1)

def dibujar_zona(cuadro):
    alto, ancho = cuadro.shape[:2]
    esquina_1 = (int(ZONA_X_MIN * ancho), int(ZONA_Y_MIN * alto))
    esquina_2 = (int(ZONA_X_MAX * ancho), int(ZONA_Y_MAX * alto))
    cv2.rectangle(cuadro, esquina_1, esquina_2, VERDE, 2)

def dibujar_estado(cuadro, activo):
    if activo:
        escribir_texto(cuadro, "ACTIVO (Ctrl der)", y=60)
    else:
        escribir_texto(cuadro, "PAUSADO (Ctrl der)", y=60, color=ROJO)

def dibujar_nariz(cuadro, nariz):
    if nariz is None:
        escribir_texto(cuadro, "No se detecta la cara")
        return
    cv2.circle(cuadro, a_pixeles(nariz, cuadro), 6, VERDE, -1)  # -1 = relleno
    escribir_texto(cuadro, f"x: {nariz.x:.3f}  y: {nariz.y:.3f}")

def leer_tecla():
    return cv2.waitKey(1) & 0xFF

def ventana_cerrada():
    return cv2.getWindowProperty(VENTANA, cv2.WND_PROP_VISIBLE) < 1

def debe_salir(tecla):
    return tecla == TECLA_ESC or ventana_cerrada()

def limitar(valor, minimo, maximo):
    return max(minimo, min(valor, maximo))

def mapear_eje(valor, zona_min, zona_max, tam_pantalla):
    t = (valor - zona_min) / (zona_max - zona_min)
    pixel = t * (tam_pantalla - 1)
    return limitar(pixel, MARGEN, tam_pantalla - 1 - MARGEN)


def nariz_a_pantalla(nariz, tam_pantalla):
    ancho, alto = tam_pantalla
    x = mapear_eje(nariz.x, ZONA_X_MIN, ZONA_X_MAX, ancho)
    y = mapear_eje(nariz.y, ZONA_Y_MIN, ZONA_Y_MAX, alto)
    return x, y

def suavizar(anterior, nuevo, alfa):
    return anterior + alfa * (nuevo - anterior)

def elegir_alfa(separacion):
    if separacion < DISTANCIA_FINA:
        return ALFA_FINO
    return ALFA

def mover_cursor(nariz, anterior, tam_pantalla):
    if anterior is None:
        anterior = pyautogui.position()
    destino = nariz_a_pantalla(nariz, tam_pantalla)
    separacion = distancia(anterior, destino)
    if separacion < ZONA_MUERTA_PX:
        pyautogui.failSafeCheck()
        return anterior
    alfa = elegir_alfa(separacion)
    x = suavizar(anterior[0], destino[0], alfa)
    y = suavizar(anterior[1], destino[1], alfa)
    pyautogui.moveTo(int(x), int(y))
    return x, y

def controlar_cursor(nariz, activo, posicion, tam_pantalla):
    if not activo or nariz is None:
        return activo, None
    try:
        return True, mover_cursor(nariz, posicion, tam_pantalla)
    except pyautogui.FailSafeException:
        return False, None

def distancia(punto_1, punto_2):
    dx = punto_2[0] - punto_1[0]
    dy = punto_2[1] - punto_1[1]
    return (dx * dx + dy * dy) ** 0.5

def crear_estado_dwell():
    return {"ancla": None, "inicio": 0.0, "ultimo_clic": float("-inf")}

def reiniciar_dwell(estado):
    estado["ancla"] = None
    estado["inicio"] = 0.0

def actualizar_dwell(estado, posicion, ahora):
    if posicion is None or en_cooldown(estado, ahora):
        reiniciar_dwell(estado)
        return 0.0
    ancla = estado["ancla"]
    if ancla is None or distancia(ancla, posicion) > RADIO_DWELL_PX:
        estado["ancla"] = posicion
        estado["inicio"] = ahora
        return 0.0
    return calcular_progreso(estado["inicio"], ahora)

def gestionar_dwell(estado, posicion, activo, ahora):
    progreso = actualizar_dwell(estado, posicion, ahora)
    if progreso >= 1.0:
        activo = hacer_clic(estado, ahora)
    return activo, progreso

def calcular_progreso(inicio, ahora):
    return limitar((ahora - inicio) / TIEMPO_DWELL, 0.0, 1.0)

def en_cooldown(estado, ahora):
    return ahora - estado["ultimo_clic"] < COOLDOWN_CLIC

def hacer_clic(estado, ahora):
    try:
        pyautogui.click()
    except pyautogui.FailSafeException:
        return False
    estado["ultimo_clic"] = ahora
    reiniciar_dwell(estado)
    return True

def dibujar_aviso_clic(cuadro, ultimo_clic, ahora):
    if ahora - ultimo_clic < DURACION_AVISO:
        escribir_texto(cuadro, "CLIC!", y=90, color=AMARILLO)

def preparar_ventana():
    cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(VENTANA, ANCHO_VISTA, ALTO_VISTA)
    cv2.setWindowProperty(VENTANA, cv2.WND_PROP_TOPMOST, 1)

def achicar_cuadro(cuadro):
    alto, ancho = cuadro.shape[:2]
    nuevo_alto = int(alto * ANCHO_VISTA / ancho)  # mantiene la proporción
    return cv2.resize(cuadro, (ANCHO_VISTA, nuevo_alto))

def hacer_clic_transparente(raiz):
    GWL_EXSTYLE = -20
    interruptores = (0x00080000    # ventana con transparencia
                     | 0x00000020  # los clics la atraviesan
                     | 0x08000000  # no roba el foco
                     | 0x00000080) # no aparece en la barra de tareas
    user32 = ctypes.windll.user32
    ventana = user32.GetParent(raiz.winfo_id())
    estilo = user32.GetWindowLongW(ventana, GWL_EXSTYLE)
    user32.SetWindowLongW(ventana, GWL_EXSTYLE, estilo | interruptores)

def crear_overlay():
    raiz = tk.Tk()
    raiz.overrideredirect(True)  # sin bordes
    raiz.attributes("-topmost", True)
    raiz.attributes("-transparentcolor", COLOR_INVISIBLE)
    raiz.geometry(f"{LADO_OVERLAY}x{LADO_OVERLAY}+0+0")
    lienzo = tk.Canvas(raiz, width=LADO_OVERLAY, height=LADO_OVERLAY,
                       bg=COLOR_INVISIBLE, highlightthickness=0)
    lienzo.pack()
    raiz.update_idletasks()  # la ventana tiene que existir antes de tocarla
    hacer_clic_transparente(raiz)
    return {"raiz": raiz, "lienzo": lienzo}

def mover_overlay(raiz):
    x, y = pyautogui.position()
    mitad = LADO_OVERLAY // 2
    raiz.geometry(f"+{x - mitad}+{y - mitad}")

def dibujar_arco(lienzo, progreso):
    inicio = GROSOR_OVERLAY
    fin = LADO_OVERLAY - GROSOR_OVERLAY
    angulo = min(progreso * 360, 359.9)
    lienzo.create_arc(inicio, inicio, fin, fin, start=90, extent=-angulo,
                      style=tk.ARC, outline=VERDE_TK, width=GROSOR_OVERLAY)

def actualizar_overlay(overlay, progreso, activo):
    overlay["lienzo"].delete("all")  # borra el arco anterior
    if activo and progreso > 0:
        mover_overlay(overlay["raiz"])
        dibujar_arco(overlay["lienzo"], progreso)
    overlay["raiz"].update()  # procesa los cambios sin bloquear

def tecla_apretada(codigo):
    return bool(ctypes.windll.user32.GetAsyncKeyState(codigo) & 0x8000)

def revisar_pausa(activo, estaba_apretada):
    apretada = tecla_apretada(TECLA_PAUSA)
    if apretada and not estaba_apretada:
        activo = not activo
    return activo, apretada

def direccion_scroll(posicion, alto_pantalla):
    if posicion is None:
        return 0
    y = posicion[1]
    distancia_abajo = alto_pantalla - y
    if ARRIBA_DESDE_PX <= y < ARRIBA_HASTA_PX:
        return 1    # arriba
    if ABAJO_DESDE_PX <= distancia_abajo < ABAJO_HASTA_PX:
        return -1   # abajo
    return 0

def dibujar_aviso_scroll(cuadro, direccion):
    if direccion == 1:
        escribir_texto(cuadro, "SCROLL ARRIBA", y=120, color=AMARILLO)
    elif direccion == -1:
        escribir_texto(cuadro, "SCROLL ABAJO", y=120, color=AMARILLO)

def crear_estado_scroll():
    return {"ultimo": float("-inf")}  # así el primer scroll es inmediato

def gestionar_scroll(estado, direccion, activo, ahora):
    if direccion == 0 or ahora - estado["ultimo"] < INTERVALO_SCROLL:
        return activo
    try:
        pyautogui.scroll(direccion * VELOCIDAD_SCROLL)
    except pyautogui.FailSafeException:
        return False  # igual que en el clic: se pausa
    estado["ultimo"] = ahora
    return activo

def posicion_para_dwell(posicion, direccion):
    if direccion != 0:
        return None  # en zona de scroll no se hace clic
    return posicion

def ejecutar_bucle(camara, detector, overlay):
    tam_pantalla = pyautogui.size()
    activo = False
    posicion = None
    pausa_apretada = False
    dwell = crear_estado_dwell()
    scroll = crear_estado_scroll()

    while True:
        cuadro = leer_cuadro_espejo(camara)
        if cuadro is None:
            break
        nariz = detectar_nariz(detector, cuadro)
        activo, pausa_apretada = revisar_pausa(activo, pausa_apretada)
        activo, posicion = controlar_cursor(nariz, activo, posicion, tam_pantalla)
        direccion = direccion_scroll(posicion, tam_pantalla[1])  # [1] = alto
        ahora = time.monotonic()
        activo = gestionar_scroll(scroll, direccion, activo, ahora)
        posicion_dwell = posicion_para_dwell(posicion, direccion)
        activo, progreso = gestionar_dwell(dwell, posicion_dwell, activo, ahora)
        actualizar_overlay(overlay, progreso, activo)
        if ventana_cerrada():   # tkinter pudo haber procesado la X
            break

        vista = achicar_cuadro(cuadro)
        dibujar_zona(vista)
        dibujar_nariz(vista, nariz)
        dibujar_estado(vista, activo)
        dibujar_aviso_clic(vista, dwell["ultimo_clic"], ahora)
        dibujar_aviso_scroll(vista, direccion)
        cv2.imshow(VENTANA, vista)

        if debe_salir(leer_tecla()):
            break


def main():
    camara = abrir_camara()
    overlay = None
    try:
        overlay = crear_overlay()
        preparar_ventana()
        with crear_detector() as detector:
            ejecutar_bucle(camara, detector, overlay)
    finally:
        if overlay is not None:
            overlay["raiz"].destroy()
        camara.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()