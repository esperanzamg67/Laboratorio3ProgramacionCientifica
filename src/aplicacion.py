"""Funciones reutilizables para la aplicación interactiva."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

import numpy as np
import pandas as pd
from PIL import Image

from src.compresion_pca import comprimir_pca, reconstruir_pca
from src.compresion_formatos import comprimir_jpeg, comprimir_webp, reconstruir_imagen
from src.metricas import calcular_metricas

CONFIGURACIONES = {"PCA": [5, 10, 20, 40, 80],
                   "JPEG": [20, 40, 60, 80, 95],
                   "WebP": [20, 40, 60, 80, 95]}
EXTENSIONES = {"PCA": ".npz", "JPEG": ".jpg", "WebP": ".webp"}
MAX_LADO = 1600
MAX_PIXELES = 1_500_000

def cargar_bytes(contenido):
    """Lee una imagen RGB sin reescalar; limita el trabajo en el servidor compartido."""
    with Image.open(BytesIO(contenido)) as im:
        ancho, alto = im.size
        if min(ancho, alto) < 7:
            raise ValueError("La imagen debe medir al menos 7 × 7 píxeles para calcular SSIM.")
        if max(ancho, alto) > MAX_LADO or ancho * alto > MAX_PIXELES:
            raise ValueError("Utiliza una imagen de hasta 1600 píxeles por lado y 1,5 megapíxeles.")
        return np.array(im.convert("RGB"))

def procesar(imagen, bytes_original, metodo, parametro):
    """Comprime, decodifica el archivo real y mide la pérdida y el costo."""
    with TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / ("imagen" + EXTENSIONES[metodo])
        inicio = perf_counter()
        if metodo == "PCA":
            parametro = min(parametro, *imagen.shape[:2])
            tamano = comprimir_pca(imagen, parametro, ruta)
        elif metodo == "JPEG":
            tamano = comprimir_jpeg(imagen, parametro, ruta)
        else:
            tamano = comprimir_webp(imagen, parametro, ruta)
        tiempo_c = perf_counter() - inicio
        inicio = perf_counter()
        reconstruida = reconstruir_pca(ruta) if metodo == "PCA" else reconstruir_imagen(ruta)
        tiempo_r = perf_counter() - inicio
        datos = ruta.read_bytes()
    metricas = calcular_metricas(imagen, reconstruida, bytes_original, tamano)
    metricas.update(Metodo=metodo, Parametro=parametro,
                    Tiempo_compresion=tiempo_c, Tiempo_reconstruccion=tiempo_r)
    return {"metricas": metricas, "reconstruida": reconstruida, "archivo": datos,
            "extension": EXTENSIONES[metodo]}

def comparar(imagen, bytes_original):
    """Evalúa en la nueva imagen las configuraciones del estudio, sin alterar el CSV."""
    candidatos = []
    for metodo, parametros in CONFIGURACIONES.items():
        if metodo == "PCA":
            parametros = sorted(set(min(k, *imagen.shape[:2]) for k in parametros))
        for parametro in parametros:
            candidatos.append(procesar(imagen, bytes_original, metodo, parametro))
    return candidatos

def recomendar(candidatos, limite_bytes):
    """Elige máximo SSIM entre los archivos que cumplen el límite.
    Si no hay candidatos viables, retorna None (nunca recomienda incumplir).
    """
    if limite_bytes <= 0:
        raise ValueError("El presupuesto debe ser positivo.")
    viables = [c for c in candidatos if c["metricas"]["Bytes_comprimido"] <= limite_bytes]
    if not viables:
        return None
    return max(viables, key=lambda c: (c["metricas"]["SSIM"],
                                       c["metricas"]["PSNR"],
                                       -c["metricas"]["Bytes_comprimido"]))

def tabla_candidatos(candidatos, limite_bytes):
    tabla = pd.DataFrame([c["metricas"] for c in candidatos])
    tabla["Cumple límite"] = tabla.Bytes_comprimido <= limite_bytes
    return tabla.sort_values(["Cumple límite", "SSIM", "Bytes_comprimido"],
                             ascending=[False, False, True])

def png_bytes(imagen):
    salida = BytesIO()
    Image.fromarray(imagen).save(salida, format="PNG")
    return salida.getvalue()

def recuperar_npz(contenido):
    """Recupera únicamente archivos PCA compatibles con el formato del proyecto."""
    if len(contenido) > 32 * 1024**2:
        raise ValueError("Archivo PCA demasiado grande.")
    esperados = {f"{tipo}_{c}.npy" for c in range(3)
                 for tipo in ("reducida", "componentes", "media")}
    with ZipFile(BytesIO(contenido)) as archivo:
        info = archivo.infolist()
        if len(info) != 9 or {i.filename for i in info} != esperados:
            raise ValueError("El archivo no corresponde al formato PCA del proyecto.")
        if sum(i.file_size for i in info) > 32 * 1024**2:
            raise ValueError("Representación PCA demasiado grande.")
    with np.load(BytesIO(contenido), allow_pickle=False) as z:
        forma = None
        canales = []
        for c in range(3):
            r, v, m = (z[f"{tipo}_{c}"] for tipo in ("reducida", "componentes", "media"))
            if r.ndim != 2 or v.ndim != 2 or m.ndim != 1:
                raise ValueError("Matrices PCA inválidas.")
            h, k = r.shape
            kv, w = v.shape
            if not (0 < k <= min(h, w, 100) and k == kv and m.shape == (w,)):
                raise ValueError("Dimensiones PCA incompatibles.")
            if max(h,w) > MAX_LADO or h*w > MAX_PIXELES:
                raise ValueError("Imagen reconstruida demasiado grande.")
            if forma is not None and forma != (h,w):
                raise ValueError("Los canales no poseen las mismas dimensiones.")
            forma = (h,w)
            if any(a.dtype.kind != "f" or not np.isfinite(a).all() for a in (r,v,m)):
                raise ValueError("Valores PCA inválidos.")
            canal = r.astype(np.float32) @ v.astype(np.float32) + m.astype(np.float32)
            if not np.isfinite(canal).all():
                raise ValueError("La reconstrucción contiene valores no finitos.")
            canales.append(canal)
    return np.clip(np.rint(np.stack(canales, axis=2)), 0, 255).astype(np.uint8)
