import numpy as np
from sklearn.decomposition import PCA
from pathlib import Path

from src.preprocesamiento import cargar_imagen
from src.preprocesamiento import guardar_imagen


def comprimir_pca(imagen, componentes, ruta):
    datos = {}

    for canal in range(3):
        matriz = imagen[:, :, canal].astype(np.float32)

        k = min(componentes, min(matriz.shape))

        modelo = PCA(n_components=k, svd_solver="full")

        reducida = modelo.fit_transform(matriz)

        datos[f"reducida_{canal}"] = reducida
        datos[f"componentes_{canal}"] = modelo.components_
        datos[f"media_{canal}"] = modelo.mean_

    np.savez_compressed(ruta, **datos)

    return Path(ruta).stat().st_size


def reconstruir_pca(ruta):
    canales = []

    with np.load(ruta, allow_pickle=False) as datos:
        for canal in range(3):
            reducida = datos[f"reducida_{canal}"]
            componentes = datos[f"componentes_{canal}"]
            media = datos[f"media_{canal}"]

            reconstruida = reducida @ componentes + media

            canales.append(reconstruida)

    imagen = np.stack(canales, axis=2)

    return np.clip(np.rint(imagen), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    imagen = cargar_imagen("datos/procesados/astronaut.png")

    ruta = "modelos/astronaut_pca_20.npz"

    tamano = comprimir_pca(imagen, 20, ruta)

    reconstruida = reconstruir_pca(ruta)

    guardar_imagen(
        reconstruida,
        "resultados/astronaut_pca_20.png"
    )

    print("Compresion PCA realizada correctamente")
    print("Componentes utilizados: 20")
    print("Tamano comprimido:", tamano, "bytes")
    print("Dimensiones:", reconstruida.shape)
