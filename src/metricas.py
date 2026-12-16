import numpy as np
import pandas as pd

from skimage.metrics import mean_squared_error
from skimage.metrics import peak_signal_noise_ratio
from skimage.metrics import structural_similarity
from pathlib import Path

from src.preprocesamiento import cargar_imagen
from src.compresion_pca import reconstruir_pca
from src.compresion_formatos import reconstruir_imagen


def calcular_metricas(original, reconstruida,
                      bytes_original, bytes_comprimido):

    mse = mean_squared_error(original, reconstruida)

    psnr = peak_signal_noise_ratio(
        original,
        reconstruida,
        data_range=255
    )

    ssim = structural_similarity(
        original,
        reconstruida,
        channel_axis=2,
        data_range=255
    )

    ahorro = (
        1 - bytes_comprimido / bytes_original
    ) * 100

    razon = bytes_original / bytes_comprimido

    return {
        "MSE": mse,
        "PSNR": psnr,
        "SSIM": ssim,
        "Bytes_original": bytes_original,
        "Bytes_comprimido": bytes_comprimido,
        "Ahorro_porcentaje": ahorro,
        "Razon_compresion": razon
    }


if __name__ == "__main__":

    ruta_original = Path(
        "datos/originales/astronaut.png"
    )

    original = cargar_imagen(ruta_original)
    bytes_original = ruta_original.stat().st_size

    archivos = {
        "PCA": "modelos/astronaut_pca_20.npz",
        "JPEG": "modelos/astronaut_jpeg_80.jpg",
        "WebP": "modelos/astronaut_webp_80.webp"
    }

    resultados = []

    for metodo, ruta in archivos.items():

        if metodo == "PCA":
            reconstruida = reconstruir_pca(ruta)
        else:
            reconstruida = reconstruir_imagen(ruta)

        metricas = calcular_metricas(
            original,
            reconstruida,
            bytes_original,
            Path(ruta).stat().st_size
        )

        metricas["Metodo"] = metodo
        resultados.append(metricas)

    tabla = pd.DataFrame(resultados)

    tabla.to_csv(
        "resultados/metricas_prueba.csv",
        index=False
    )

    print(tabla.round(4).to_string(index=False))
