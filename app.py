import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from time import perf_counter

from src.compresion_pca import comprimir_pca
from src.compresion_pca import reconstruir_pca
from src.compresion_formatos import comprimir_jpeg
from src.compresion_formatos import comprimir_webp
from src.compresion_formatos import reconstruir_imagen
from src.metricas import calcular_metricas

st.set_page_config(
    page_title="Compresion de imagenes",
    layout="wide"
)

st.title("Sistema de compresion de imagenes")
st.write("Laboratorio 3 - Programacion Cientifica")
st.write("Comparacion de PCA, JPEG y WebP")

st.sidebar.header("Configuracion")

archivos = sorted(
    Path("datos/originales").glob("*.png")
)

opciones = [archivo.name for archivo in archivos]

origen = st.sidebar.radio(
    "Origen de la imagen",
    ["Dataset", "Subir imagen"]
)

if origen == "Dataset":
    seleccion = st.sidebar.selectbox(
        "Seleccionar imagen", opciones
    )
    ruta = Path("datos/originales") / seleccion
    imagen = np.array(Image.open(ruta).convert("RGB"))
    bytes_original = ruta.stat().st_size

else:
    archivo = st.sidebar.file_uploader(
        "Subir imagen",
        type=["png", "jpg", "jpeg", "webp"]
    )

    if archivo is None:
        st.info("Sube una imagen para continuar.")
        st.stop()

    imagen = np.array(
        Image.open(archivo).convert("RGB")
    )
    bytes_original = archivo.size

metodo = st.sidebar.selectbox(
    "Metodo de compresion",
    ["PCA", "JPEG", "WebP"]
)

if metodo == "PCA":
    parametro = st.sidebar.slider(
        "Numero de componentes",
        1, min(100, imagen.shape[0], imagen.shape[1]),
        min(20, imagen.shape[0], imagen.shape[1])
    )
else:
    parametro = st.sidebar.slider(
        "Calidad", 1, 100, 80
    )

st.subheader("Imagen original")
st.image(imagen, width=350)

if st.sidebar.button("Comprimir imagen"):

    with TemporaryDirectory() as carpeta:

        inicio = perf_counter()

        if metodo == "PCA":
            ruta = Path(carpeta) / "imagen.npz"
            tamano = comprimir_pca(
                imagen, parametro, ruta
            )

        elif metodo == "JPEG":
            ruta = Path(carpeta) / "imagen.jpg"
            tamano = comprimir_jpeg(
                imagen, parametro, ruta
            )

        else:
            ruta = Path(carpeta) / "imagen.webp"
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
            imagen,
            reconstruida,
            bytes_original,
            tamano
        )

        st.subheader("Comparacion visual")

        col1, col2 = st.columns(2)

        with col1:
            st.image(imagen, caption="Original")

        with col2:
            st.image(
                reconstruida,
                caption=f"Reconstruida con {metodo}"
            )

        st.subheader("Metricas de calidad")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("MSE", f"{metricas['MSE']:.2f}")
        c2.metric("PSNR", f"{metricas['PSNR']:.2f} dB")
        c3.metric("SSIM", f"{metricas['SSIM']:.4f}")
        c4.metric(
            "Ahorro",
            f"{metricas['Ahorro_porcentaje']:.2f}%"
        )

        st.subheader("Rendimiento")

        st.write("Tamano original:", bytes_original, "bytes")
        st.write("Tamano comprimido:", tamano, "bytes")
        st.write(
            "Tiempo de compresion:",
            round(tiempo_compresion, 4), "s"
        )
        st.write(
            "Tiempo de reconstruccion:",
            round(tiempo_reconstruccion, 4), "s"
        )

        st.download_button(
            "Descargar archivo comprimido",
            data=ruta.read_bytes(),
            file_name=ruta.name
        )

st.divider()

st.subheader("Resultados experimentales")

ruta_csv = Path("resultados/experimentos.csv")

if ruta_csv.exists():
    tabla = pd.read_csv(ruta_csv)
    st.dataframe(tabla)

    st.download_button(
        "Descargar resultados CSV",
        data=ruta_csv.read_bytes(),
        file_name="experimentos.csv",
        mime="text/csv"
    )

st.subheader("Graficos experimentales")

for grafico in sorted(Path("graficos").glob("*.png")):
    st.image(grafico, caption=grafico.stem)
