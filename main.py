import time
from pathlib import Path

import cv2
import mediapipe as mp

RUTA_MODELO = Path(__file__).parent / "face_landmarker.task"
INDICE_NARIZ = 1
TECLA_ESC = 27
VERDE = (0, 255, 0)
VENTANA = "Control con la cabeza"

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


def escribir_texto(cuadro, texto):
    cv2.putText(cuadro, texto, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, VERDE, 2)


def dibujar_nariz(cuadro, nariz):
    if nariz is None:
        escribir_texto(cuadro, "No se detecta la cara")
        return
    cv2.circle(cuadro, a_pixeles(nariz, cuadro), 6, VERDE, -1)  # -1 = relleno
    escribir_texto(cuadro, f"x: {nariz.x:.3f}  y: {nariz.y:.3f}")

def debe_salir():
    tecla = cv2.waitKey(1) & 0xFF  # nos quedamos con el código de la tecla
    cerrada = cv2.getWindowProperty(VENTANA, cv2.WND_PROP_VISIBLE) < 1
    return tecla == TECLA_ESC or cerrada


def ejecutar_bucle(camara, detector):
    while True:
        cuadro = leer_cuadro_espejo(camara)
        if cuadro is None:
            break
        nariz = detectar_nariz(detector, cuadro)
        dibujar_nariz(cuadro, nariz)
        cv2.imshow(VENTANA, cuadro)
        if debe_salir():
            break


def main():
    camara = abrir_camara()
    try:
        with crear_detector() as detector:
            ejecutar_bucle(camara, detector)
    finally:
        camara.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()