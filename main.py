import time
from pathlib import Path

import cv2
import mediapipe as mp

import pyautogui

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
TECLA_P = ord("p")   # ord() da el código numérico de una letra
ROJO = (0, 0, 255)   # OpenCV usa el orden BGR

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
    cv2.putText(cuadro, texto, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)


def dibujar_zona(cuadro):
    alto, ancho = cuadro.shape[:2]
    esquina_1 = (int(ZONA_X_MIN * ancho), int(ZONA_Y_MIN * alto))
    esquina_2 = (int(ZONA_X_MAX * ancho), int(ZONA_Y_MAX * alto))
    cv2.rectangle(cuadro, esquina_1, esquina_2, VERDE, 2)


def dibujar_estado(cuadro, activo):
    if activo:
        escribir_texto(cuadro, "ACTIVO (P: pausar)", y=60)
    else:
        escribir_texto(cuadro, "PAUSADO (P: activar)", y=60, color=ROJO)


def dibujar_nariz(cuadro, nariz):
    if nariz is None:
        escribir_texto(cuadro, "No se detecta la cara")
        return
    cv2.circle(cuadro, a_pixeles(nariz, cuadro), 6, VERDE, -1)  # -1 = relleno
    escribir_texto(cuadro, f"x: {nariz.x:.3f}  y: {nariz.y:.3f}")

def leer_tecla():
    return cv2.waitKey(1) & 0xFF

def debe_salir(tecla):
    cerrada = cv2.getWindowProperty(VENTANA, cv2.WND_PROP_VISIBLE) < 1
    return tecla == TECLA_ESC or cerrada


def ejecutar_bucle(camara, detector):
    tam_pantalla = pyautogui.size()
    activo = False    # arrancamos en PAUSA
    posicion = None   # última posición suavizada

    while True:
        cuadro = leer_cuadro_espejo(camara)
        if cuadro is None:
            break
        nariz = detectar_nariz(detector, cuadro)
        activo, posicion = controlar_cursor(nariz, activo, posicion, tam_pantalla)

        dibujar_zona(cuadro)
        dibujar_nariz(cuadro, nariz)
        dibujar_estado(cuadro, activo)
        cv2.imshow(VENTANA, cuadro)

        tecla = leer_tecla()
        if tecla in (TECLA_P, ord("P")):
            activo = not activo
        if debe_salir(tecla):
            break


def main():
    camara = abrir_camara()
    try:
        with crear_detector() as detector:
            ejecutar_bucle(camara, detector)
    finally:
        camara.release()
        cv2.destroyAllWindows()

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

def mover_cursor(nariz, anterior, tam_pantalla):
    if anterior is None:
        anterior = pyautogui.position()
    destino_x, destino_y = nariz_a_pantalla(nariz, tam_pantalla)
    x = suavizar(anterior[0], destino_x, ALFA)
    y = suavizar(anterior[1], destino_y, ALFA)
    pyautogui.moveTo(int(x), int(y))
    return x, y

def controlar_cursor(nariz, activo, posicion, tam_pantalla):
    if not activo or nariz is None:
        return activo, None
    try:
        return True, mover_cursor(nariz, posicion, tam_pantalla)
    except pyautogui.FailSafeException:
        return False, None


if __name__ == "__main__":
    main()