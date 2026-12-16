"""Laboratorio 3 – aplicación de compresión y reconstrucción de imágenes."""
import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

from src.aplicacion import (cargar_bytes, procesar, comparar, recomendar,
                            recuperar_npz, png_bytes, tabla_candidatos)

RAIZ = Path(__file__).resolve().parent
DATOS = RAIZ / "datos" / "originales"
RESULTADOS = RAIZ / "resultados"
METODOS = ("PCA", "JPEG", "WebP")

st.set_page_config(page_title="Compresión de imágenes | UCN", page_icon="🖼️", layout="wide")
st.sidebar.title("Laboratorio 3")
st.sidebar.caption("Programación Científica · UCN")
pagina = st.sidebar.radio("Navegación", ["Compresor", "Reconstruir PCA", "Introducción",
    "Metodología", "Diseño de software", "Resultados y discusión", "Conclusiones", "Referencias"])

def titulo(nombre, subtitulo):
    st.title(nombre)
    st.caption(subtitulo)

def mostrar_resultado(resultado, original, nombre):
    m = resultado["metricas"]
    st.subheader(f"{m['Metodo']} · parámetro {m['Parametro']}")
    a, b = st.columns(2)
    a.image(original, caption="Original RGB", use_container_width=True)
    b.image(resultado["reconstruida"], caption="Reconstrucción", use_container_width=True)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("MSE ↓", f"{m['MSE']:.2f}")
    c2.metric("PSNR ↑", f"{m['PSNR']:.2f} dB")
    c3.metric("SSIM ↑", f"{m['SSIM']:.4f}")
    c4.metric("Ahorro", f"{m['Ahorro_porcentaje']:.2f}%")
    st.write(f"**Original:** {m['Bytes_original']:,} bytes · **Comprimido:** {m['Bytes_comprimido']:,} bytes")
    st.write(f"**Compresión:** {m['Tiempo_compresion']:.4f} s · **Reconstrucción:** {m['Tiempo_reconstruccion']:.4f} s")
    if m["Ahorro_porcentaje"] < 0:
        st.warning("El archivo resultante ocupa más espacio que el original.")
    prefijo = Path(nombre).stem + "_" + m["Metodo"].lower()
    a,b = st.columns(2)
    a.download_button("Descargar archivo comprimido", resultado["archivo"],
                      prefijo + resultado["extension"], mime="application/octet-stream")
    b.download_button("Descargar reconstrucción PNG", png_bytes(resultado["reconstruida"]),
                      prefijo + "_reconstruida.png", mime="image/png")

def compresor():
    titulo("Compresión de imágenes", "Compara PCA, JPEG y WebP con una imagen del estudio o una imagen propia.")
    origen = st.radio("Origen", ["Dataset", "Subir imagen"], horizontal=True)
    if origen == "Dataset":
        archivos = sorted(DATOS.glob("*.png"))
        if not archivos:
            st.error("No se encontraron las imágenes del dataset."); return
        ruta = st.selectbox("Imagen", archivos, format_func=lambda p: p.name)
        nombre, contenido = ruta.name, ruta.read_bytes()
    else:
        subida = st.file_uploader("Imagen PNG, JPEG o WebP", type=["png","jpg","jpeg","webp"])
        if subida is None:
            st.info("Selecciona una imagen para empezar."); return
        nombre, contenido = subida.name, subida.getvalue()
    try:
        imagen = cargar_bytes(contenido)
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        st.error(f"No se pudo abrir la imagen: {exc}"); return
    col1,col2 = st.columns([1,2])
    col1.image(imagen, caption="Imagen de entrada", use_container_width=True)
    col2.markdown(f"**{nombre}**  \n{imagen.shape[1]} × {imagen.shape[0]} px · {len(contenido):,} bytes")
    modo = col2.radio("Modo de trabajo", ["Recomendar según tamaño máximo", "Compresión manual"])
    firma_base = (hashlib.sha256(contenido).hexdigest(), modo)
    if modo == "Compresión manual":
        met = col2.selectbox("Método", METODOS)
        limite_k = min(100, *imagen.shape[:2])
        p = col2.slider("Componentes PCA" if met=="PCA" else "Calidad",
                        1, limite_k if met=="PCA" else 100,
                        min(20,limite_k) if met=="PCA" else 80)
        firma = firma_base + (met,p)
        if col2.button("Comprimir imagen", type="primary"):
            with st.spinner("Procesando imagen..."):
                try:
                    st.session_state["manual"] = (firma, procesar(imagen,len(contenido),met,p))
                except Exception as exc:
                    st.session_state.pop("manual",None)
                    st.error(f"No se pudo comprimir: {exc}")
        guardado = st.session_state.get("manual")
        if guardado and guardado[0] == firma:
            mostrar_resultado(guardado[1],imagen,nombre)
    else:
        presupuesto = col2.number_input("Tamaño máximo del archivo (KiB = 1024 bytes)",
                    min_value=0.01, value=max(0.01,round(len(contenido)/2048,2)), step=1.0,
                    format="%.2f", key=f"presupuesto_{firma_base[0][:12]}")
        max_bytes = int(presupuesto*1024)
        col2.caption("Se comparan las configuraciones del estudio y se elige el SSIM más alto entre las que caben en el límite. No es una búsqueda exhaustiva de todos los parámetros.")
        if col2.button("Comparar y recomendar", type="primary"):
            with st.spinner("Evaluando los métodos y reconstruyendo los candidatos..."):
                try:
                    st.session_state["comparacion"] = (firma_base, comparar(imagen,len(contenido)))
                except Exception as exc:
                    st.session_state.pop("comparacion",None)
                    st.error(f"No se pudo completar la comparación: {exc}")
        guardado = st.session_state.get("comparacion")
        if guardado and guardado[0] == firma_base:
            candidatos = guardado[1]
            mejor = recomendar(candidatos,max_bytes)
            tabla = tabla_candidatos(candidatos,max_bytes)
            if mejor is None:
                menor = min(candidatos,key=lambda c:c["metricas"]["Bytes_comprimido"])
                st.warning(f"Ninguna configuración evaluada cumple {max_bytes:,} bytes. El candidato más pequeño mide {menor['metricas']['Bytes_comprimido']:,} bytes. Aumenta el límite.")
            else:
                m = mejor["metricas"]
                st.success(f"Recomendación: {m['Metodo']}, parámetro {m['Parametro']}. Usa {m['Bytes_comprimido']:,} de {max_bytes:,} bytes, con SSIM {m['SSIM']:.4f}.")
                mostrar_resultado(mejor,imagen,nombre)
            st.subheader("Comparación por método")
            columnas = st.columns(3)
            for columna, metodo in zip(columnas,METODOS):
                grupo = [c for c in candidatos if c["metricas"]["Metodo"]==metodo]
                eleccion = recomendar(grupo,max_bytes)
                valido = eleccion is not None
                eleccion = eleccion or min(grupo,key=lambda c:c["metricas"]["Bytes_comprimido"])
                m = eleccion["metricas"]
                columna.markdown(f"**{metodo} · parámetro {m['Parametro']}**")
                columna.image(eleccion["reconstruida"],use_container_width=True)
                columna.write(f"{m['Bytes_comprimido']:,} bytes · SSIM {m['SSIM']:.4f}")
                if valido: columna.success("Cumple límite")
                else: columna.warning("No cumple; se muestra el más pequeño")
            st.dataframe(tabla[["Metodo","Parametro","Bytes_comprimido","SSIM","PSNR",
                         "MSE","Ahorro_porcentaje","Cumple límite"]],hide_index=True,use_container_width=True)
            st.scatter_chart(tabla,x="Bytes_comprimido",y="SSIM",color="Metodo")
            st.download_button("Descargar comparación CSV",tabla.to_csv(index=False).encode(),
                               "comparacion_interactiva.csv","text/csv")

def reconstruccion():
    titulo("Reconstrucción PCA", "Recupera una imagen a partir de las matrices guardadas en un archivo NPZ del proyecto.")
    archivo = st.file_uploader("Archivo comprimido PCA (.npz)",type=["npz"])
    if archivo is None: return
    try:
        imagen = recuperar_npz(archivo.getvalue())
        st.image(imagen,caption=f"Reconstrucción · {imagen.shape[1]} × {imagen.shape[0]} px",width=520)
        st.download_button("Descargar imagen PNG",png_bytes(imagen),Path(archivo.name).stem+".png","image/png")
        st.info("La reconstrucción aproxima la imagen original; la información descartada por PCA no se recupera.")
    except Exception as exc:
        st.error(f"No se pudo reconstruir el archivo: {exc}")

def introduccion():
    titulo("Introducción","Problema, motivación y objetivos")
    st.markdown("""
    Las imágenes digitales ocupan espacio en disco y consumen ancho de banda al transferirse.
    Reducir su tamaño es útil, pero la compresión con pérdida puede eliminar detalles relevantes.
    El problema es decidir cuánto comprimir y qué técnica utilizar sin deteriorar excesivamente la calidad visual.

    **Objetivo general.** Desarrollar una aplicación que compare PCA, JPEG y WebP y permita
    seleccionar una configuración de compresión con base en tamaño, fidelidad y tiempo de ejecución.

    **Objetivos específicos**
    - Representar imágenes a través de matrices NumPy y aplicar PCA por canal.
    - Comprimir y reconstruir imágenes con tres métodos y distintas configuraciones.
    - Medir el error, la similitud estructural, el ahorro real de almacenamiento y el tiempo.
    - Organizar y analizar los resultados mediante Pandas y presentar una herramienta interactiva.
    """)
    st.subheader("Datos utilizados")
    st.write("Ocho imágenes de ejemplo de la colección scikit-image, con contenidos y tamaños diversos: personas, objetos, escenas y una imagen binaria (caballo). El estudio conserva los PNG de origen y los representa como matrices RGB de 8 bits.")
    tabla=pd.read_csv(RESULTADOS/"dataset.csv")
    st.dataframe(tabla,hide_index=True,use_container_width=True)
    columnas=st.columns(4)
    for i,p in enumerate(sorted(DATOS.glob("*.png"))):
        columnas[i%4].image(str(p),caption=p.name,use_container_width=True)

def metodologia():
    titulo("Metodología","Flujo de procesamiento y fundamento de las técnicas")
    st.image((RAIZ/"docs"/"pipeline.svg").read_text(),use_container_width=True)
    st.markdown("""
    **Preprocesamiento.** OpenCV lee el PNG y convierte BGR a RGB; NumPy representa cada canal
    como una matriz de enteros de 8 bits. Se comprueba que el PNG procesado conserva los píxeles
    de la imagen original en RGB. No se redimensionan las imágenes del estudio.

    **PCA.** Para cada uno de los tres canales se ajusta PCA mediante SVD sobre una matriz
    de píxeles de alto H y ancho W. La matriz se centra, se eligen k componentes y se guarda
    la representación reducida (H × k), la base (k × W) y la media (W) en un NPZ comprimido.
    """)
    st.latex(r"Z=(X-\mu)V^T,\qquad \widehat X=ZV+\mu")
    st.write("La reconstrucción multiplica las matrices, añade la media y redondea y recorta al intervalo 0–255. Un k mayor suele mejorar la fidelidad a costa de guardar más coeficientes. La reducción dimensional no garantiza un archivo menor que un PNG ya comprimido.")
    st.markdown("""
    **JPEG y WebP.** Pillow codifica ambos formatos con parámetros de calidad; se vuelve a
    leer el archivo generado antes de evaluar las métricas. JPEG emplea una representación
    transformada y cuantización; WebP utiliza predicción y codificación con pérdida. Sus
    escalas de calidad no representan exactamente la misma pérdida.

    **Diseño experimental.** 8 imágenes × 3 métodos × 5 configuraciones = 120 experimentos.
    PCA: 5, 10, 20, 40 y 80 componentes. JPEG y WebP: calidad 20, 40, 60, 80 y 95.
    El pipeline se ejecutó en el servidor Enterprise de la UCN; los resultados históricos
    se leen desde CSV, sin recalcularlos al abrir la aplicación.

    **Métricas:** MSE (menor es mejor), PSNR en dB (mayor es mejor), SSIM (más cercano a 1,
    mayor similitud), ahorro porcentual, razón de compresión y tiempos de codificación y
    reconstrucción. El tamaño se mide sobre archivos reales, no sobre una matriz idealizada.
    """)
    st.latex(r"Ahorro\;(\%)=100\left(1-\frac{bytes_{comprimido}}{bytes_{original}}\right)")
    st.markdown("**Herramientas.** NumPy: matrices y operaciones; Pandas: tablas y agrupaciones; OpenCV: lectura y conversión de color; Scikit-learn: PCA; Scikit-image: métricas; Pillow: codificación; Matplotlib: gráficos; Streamlit: interfaz.")

def diseno():
    titulo("Diseño de software","Diagrama UML de componentes")
    st.image((RAIZ/"docs"/"uml.svg").read_text(),use_container_width=True)
    st.markdown("""
    El diseño separa la interfaz (app.py), la coordinación de las operaciones interactivas
    (src/aplicacion.py), los algoritmos reutilizables y el pipeline experimental (main.py).
    Ambos flujos comparten las funciones de compresión, reconstrucción y métricas.
    La interfaz utiliza los resultados históricos y crea los nuevos archivos en directorios
    temporales; no sobrescribe los resultados del estudio.

    **Persistencia.** Los datos originales y procesados, archivos comprimidos, CSV y
    gráficos se organizan en carpetas independientes. Las descargas interactivas se
    mantienen en memoria de sesión. El proyecto incluye instrucciones y dependencias.
    """)

def resultados():
    titulo("Resultados y discusión","Resultados históricos de los 120 experimentos del servidor UCN")
    datos=pd.read_csv(RESULTADOS/"experimentos.csv")
    resumen=datos.groupby("Metodo")[["MSE","PSNR","SSIM","Ahorro_porcentaje","Tiempo_compresion","Tiempo_reconstruccion"]].mean().reindex(["PCA","JPEG","WebP"])
    st.dataframe(resumen.round(4),use_container_width=True)
    st.caption("Promedios aritméticos de las 40 pruebas por método; no comparan presupuestos de almacenamiento idénticos.")
    st.markdown("""
    **WebP** presenta el menor error (MSE 23,68), mayor SSIM medio (0,9371) y mayor
    ahorro promedio (77,49 %) entre las configuraciones estudiadas. **JPEG** comprime
    más rápidamente (0,0016 s en promedio). **PCA** permite controlar el número de
    componentes y estudiar la relación fidelidad–dimensionalidad, pero su NPZ almacena
    coeficientes y bases que pueden superar el tamaño de un PNG.
    """)
    st.subheader("Explorar experimentos")
    a,b,c=st.columns(3)
    img=a.selectbox("Imagen",["Todas"]+sorted(datos.Imagen.unique().tolist()))
    met=b.multiselect("Método",list(METODOS),default=list(METODOS))
    variable=c.selectbox("Métrica",["SSIM","PSNR","MSE","Ahorro_porcentaje","Tiempo_compresion","Tiempo_reconstruccion"])
    filtrado=datos[datos.Metodo.isin(met)]
    if img!="Todas":filtrado=filtrado[filtrado.Imagen==img]
    if filtrado.empty:st.info("Selecciona uno o más métodos.")
    else:
        agrupado=filtrado.groupby(["Metodo","Parametro"])[variable].mean().reset_index()
        st.line_chart(agrupado.pivot(index="Parametro",columns="Metodo",values=variable))
        st.caption("PCA usa componentes; JPEG y WebP usan calidad. Los valores del eje no son equivalentes entre métodos.")
        st.scatter_chart(filtrado,x="Bytes_comprimido",y="SSIM",color="Metodo")
        st.dataframe(filtrado,hide_index=True,use_container_width=True)
    st.subheader("¿Por qué PCA tiene ahorro negativo?")
    horse=datos[datos.Imagen=="horse.png"]
    st.write("El PNG del caballo ocupa solo 2.983 bytes. La representación PCA de 80 componentes ocupa 527.722 bytes; la diferencia genera un ahorro de −17.590,98 %. Esta imagen, muy compresible en PNG, influye fuertemente en el promedio de los porcentajes.")
    robusto=datos.groupby("Metodo").agg(Mediana_ahorro=("Ahorro_porcentaje","median"),
                 Original_total=("Bytes_original","sum"),Comprimido_total=("Bytes_comprimido","sum"))
    robusto["Ahorro agregado (%)"]=100*(1-robusto.Comprimido_total/robusto.Original_total)
    st.dataframe(robusto[["Mediana_ahorro","Ahorro agregado (%)"]].round(2),use_container_width=True)
    st.caption("El ahorro agregado suma los bytes de todas las configuraciones de cada método; no es la reducción de una única colección comprimida.")
    st.markdown("**Selección de la solución:** se conservan los tres métodos y se recomienda, por imagen, el candidato de mayor SSIM que cumpla el tamaño máximo. Si ninguno cabe, se informa en vez de prometer un resultado imposible.")
    st.subheader("Gráficos originales del pipeline")
    for p in sorted((RAIZ/"graficos").glob("*.png")):
        with st.expander(p.stem.replace("_"," ")):
            st.image(str(p),use_container_width=True)
    st.download_button("Descargar experimentos históricos CSV", (RESULTADOS/"experimentos.csv").read_bytes(),"experimentos.csv","text/csv")
    st.download_button("Descargar resumen histórico CSV", (RESULTADOS/"resumen.csv").read_bytes(),"resumen.csv","text/csv")

def conclusiones():
    titulo("Conclusiones","Aprendizajes, limitaciones y trabajo futuro")
    st.markdown("""
    - Se logró implementar y comparar tres métodos de compresión con reconstrucción y medición
      de calidad, integrando visión artificial, NumPy, PCA, Pandas y una interfaz Streamlit.
    - En las configuraciones del estudio, WebP presentó el mejor compromiso promedio de calidad y
      almacenamiento; JPEG fue el más rápido. Esto orienta la elección, pero no garantiza
      superioridad universal ni equivalencia de parámetros.
    - PCA permitió reducir componentes de cada canal y observar el compromiso entre el rango
      de la representación y el error. Su representación matricial no es necesariamente una
      solución eficiente de almacenamiento respecto de formatos optimizados, como muestra horse.png.
    - El criterio de decisión debe depender de la imagen y de la restricción de almacenamiento.
      Seleccionar por SSIM entre los candidatos viables utiliza una restricción medible.

    **Limitaciones.** Solo ocho imágenes de ejemplo; cinco configuraciones por método;
    tiempos medidos en un entorno de hardware concreto sin repeticiones sistemáticas;
    pérdida de información y ausencia de evaluación perceptual humana. La media del ahorro
    es sensible a archivos originales pequeños; JPEG y WebP no comparten una escala de calidad
    equivalente con PCA. La aplicación interactiva limita el tamaño de las imágenes para
    evitar un consumo excesivo en el servidor compartido. Las métricas se calculan sobre RGB
    y el tamaño de referencia es el archivo original, incluso si contiene otros modos de color.

    **Mejoras futuras.** Incorporar un dataset mayor, comparar curvas a presupuestos de bytes
    comunes, repetir mediciones de tiempo, analizar varianza explicada de PCA y cuantizar
    coeficientes para reducir el tamaño de su formato.
    """)

def referencias():
    titulo("Referencias","Datos, fundamentos teóricos y herramientas")
    st.markdown("""
    - Scikit-image. [Colección de imágenes de ejemplo](https://scikit-image.org/docs/stable/api/skimage.data.html).
    - Jolliffe, I. T. & Cadima, J. (2016). *Principal component analysis: a review and recent developments*. [DOI](https://doi.org/10.1098/rsta.2015.0202).
    - Wang, Z., Bovik, A. C., Sheikh, H. R. & Simoncelli, E. P. (2004). *Image quality assessment: from error visibility to structural similarity*. [DOI](https://doi.org/10.1109/TIP.2003.819861).
    - [NumPy](https://numpy.org/), [Pandas](https://pandas.pydata.org/), [OpenCV](https://opencv.org/),
      [Scikit-learn](https://scikit-learn.org/), [Scikit-image](https://scikit-image.org/),
      [Pillow](https://python-pillow.org/), [Matplotlib](https://matplotlib.org/) y [Streamlit](https://streamlit.io/).
    - Google Developers. [WebP: formato de imagen](https://developers.google.com/speed/webp).
    """)

PAGINAS={"Compresor":compresor,"Reconstruir PCA":reconstruccion,"Introducción":introduccion,
         "Metodología":metodologia,"Diseño de software":diseno,"Resultados y discusión":resultados,
         "Conclusiones":conclusiones,"Referencias":referencias}
PAGINAS[pagina]()
