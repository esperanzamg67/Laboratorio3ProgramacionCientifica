from PIL import Image
from pathlib import Path
import numpy as np

from src.preprocesamiento import cargar_imagen


def comprimir_jpeg(imagen, calidad, ruta):
    Image.fromarray(imagen).save(
        ruta,
        format="JPEG",
        quality=calidad,
        optimize=True
    )

    return Path(ruta).stat().st_size


def comprimir_webp(imagen, calidad, ruta):
    Image.fromarray(imagen).save(
        ruta,
        format="WEBP",
        quality=calidad,
        method=4
    )

    return Path(ruta).stat().st_size


def reconstruir_imagen(ruta):
    with Image.open(ruta) as imagen:
        return np.array(imagen.convert("RGB"))


if __name__ == "__main__":
    imagen = cargar_imagen(
        "datos/procesados/astronaut.png"
    )

    ruta_jpeg = "modelos/astronaut_jpeg_80.jpg"
    ruta_webp = "modelos/astronaut_webp_80.webp"

    tamano_jpeg = comprimir_jpeg(
        imagen, 80, ruta_jpeg
    )

    tamano_webp = comprimir_webp(
        imagen, 80, ruta_webp
    )

    print("Compresion JPEG correcta")
    print("Tamano JPEG:", tamano_jpeg, "bytes")

    print("Compresion WebP correcta")
    print("Tamano WebP:", tamano_webp, "bytes")

    print("Dimensiones JPEG:",
          reconstruir_imagen(ruta_jpeg).shape)

    print("Dimensiones WebP:",
          reconstruir_imagen(ruta_webp).shape)
