import cv2
import numpy as np
from pathlib import Path


def cargar_imagen(ruta):
    imagen = cv2.imread(str(ruta))

    if imagen is None:
        raise ValueError("No se pudo cargar la imagen")

    return cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)


def preprocesar_imagen(imagen):
    return np.asarray(imagen, dtype=np.uint8)


def guardar_imagen(imagen, ruta):
    imagen_bgr = cv2.cvtColor(imagen, cv2.COLOR_RGB2BGR)

    if not cv2.imwrite(str(ruta), imagen_bgr):
        raise IOError("No se pudo guardar la imagen")


def procesar_dataset():
    origen = Path("datos/originales")
    destino = Path("datos/procesados")
    destino.mkdir(parents=True, exist_ok=True)

    for archivo in sorted(origen.glob("*.png")):
        imagen = cargar_imagen(archivo)
        procesada = preprocesar_imagen(imagen)

        guardar_imagen(procesada, destino / archivo.name)

        print(archivo.name, procesada.shape, "OK")


if __name__ == "__main__":
    procesar_dataset()
