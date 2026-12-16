import pandas as pd
import numpy as np
from pathlib import Path
from time import perf_counter

from src.preprocesamiento import cargar_imagen
from src.compresion_pca import comprimir_pca
from src.compresion_pca import reconstruir_pca
from src.compresion_formatos import comprimir_jpeg
from src.compresion_formatos import comprimir_webp
from src.compresion_formatos import reconstruir_imagen
from src.metricas import calcular_metricas


def ejecutar_experimentos():

    resultados = []

    configuraciones = {
        "PCA": [5, 10, 20, 40, 80],
        "JPEG": [20, 40, 60, 80, 95],
        "WebP": [20, 40, 60, 80, 95]
    }

    archivos = sorted(
        Path("datos/originales").glob("*.png")
    )

    for archivo in archivos:

        original = cargar_imagen(archivo)

        imagen = cargar_imagen(
            Path("datos/procesados") / archivo.name
        )

        if not np.array_equal(original, imagen):
            raise ValueError("Preprocesamiento alterado")

        bytes_original = archivo.stat().st_size

        for metodo, parametros in configuraciones.items():

            for parametro in parametros:

                nombre = (
                    f"{archivo.stem}_"
                    f"{metodo.lower()}_{parametro}"
                )

                if metodo == "PCA":
                    ruta = Path("modelos") / (nombre + ".npz")
                    inicio = perf_counter()
                    tamano = comprimir_pca(
                        imagen, parametro, ruta
                    )

                elif metodo == "JPEG":
                    ruta = Path("modelos") / (nombre + ".jpg")
                    inicio = perf_counter()
                    tamano = comprimir_jpeg(
                        imagen, parametro, ruta
                    )

                else:
                    ruta = Path("modelos") / (nombre + ".webp")
                    inicio = perf_counter()
                    tamano = comprimir_webp(
                        imagen, parametro, ruta
                    )

                tiempo_compresion = perf_counter() - inicio

                inicio = perf_counter()

                if metodo == "PCA":
                    reconstruida = reconstruir_pca(ruta)
                else:
                    reconstruida = reconstruir_imagen(ruta)

                tiempo_reconstruccion = perf_counter() - inicio

                metricas = calcular_metricas(
                    original,
                    reconstruida,
                    bytes_original,
                    tamano
                )

                metricas["Imagen"] = archivo.name
                metricas["Metodo"] = metodo
                metricas["Parametro"] = parametro
                metricas["Tiempo_compresion"] = tiempo_compresion
                metricas["Tiempo_reconstruccion"] = tiempo_reconstruccion

                resultados.append(metricas)

                print(
                    archivo.name,
                    metodo,
                    parametro,
                    "OK",
                    flush=True
                )

    tabla = pd.DataFrame(resultados)

    tabla.to_csv(
        "resultados/experimentos.csv",
        index=False
    )

    print("Total de experimentos:", len(tabla))

    resumen = tabla.groupby("Metodo")[
        ["MSE", "PSNR", "SSIM",
         "Ahorro_porcentaje",
         "Tiempo_compresion",
         "Tiempo_reconstruccion"]
    ].mean()

    resumen.to_csv("resultados/resumen.csv")

    print(resumen.round(4).to_string())


if __name__ == "__main__":
    ejecutar_experimentos()
