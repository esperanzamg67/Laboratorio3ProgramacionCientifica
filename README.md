# Laboratorio 3 - Programación Científica

## Sistema de compresión de imágenes

Proyecto desarrollado en el servidor Enterprise de la Universidad Católica del Norte.

El sistema compara tres métodos de compresión de imágenes:

- PCA
- JPEG
- WebP

## Instalación

pip install -r requirements.txt

## Ejecución del pipeline

python main.py

## Interfaz interactiva

streamlit run app.py

## Resultados

Se realizaron 120 experimentos y se generaron 6 gráficos.

Las métricas evaluadas son MSE, PSNR, SSIM,
porcentaje de ahorro, tamaño de archivo y tiempos
de compresión y reconstrucción.

## Estructura del proyecto

- datos/: imágenes utilizadas.
- src/: código fuente.
- modelos/: modelos de compresión.
- resultados/: resultados experimentales.
- graficos/: visualizaciones.
- main.py: pipeline principal.
- app.py: interfaz interactiva.
- requirements.txt: dependencias.
