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

## Aplicación final y documentación

La aplicación contiene ocho secciones: Compresor, Reconstruir PCA, Introducción,
Metodología, Diseño de software, Resultados y discusión, Conclusiones y Referencias.
Selecciona una imagen del dataset o sube una imagen RGB, PNG/JPEG/WebP. En modo
manual puedes elegir método y parámetro; en modo recomendación, se prueban las
configuraciones experimentales y se selecciona el mayor SSIM que cumpla un tamaño
máximo expresado en KiB (1 KiB = 1024 bytes). Si ninguna cabe, no se recomienda
un archivo que incumpla el límite. Puedes descargar el archivo comprimido, la
reconstrucción y la comparación CSV. Los NPZ PCA del proyecto se pueden abrir en
Reconstruir PCA. El modo interactivo admite hasta 1600 px por lado, 1,5 MP y un
mínimo de 7 × 7 px, sin redimensionar silenciosamente.

Los gráficos y CSV históricos se mantienen sin cambios. El pipeline de experimentación
se vuelve a ejecutar solo si se solicita explícitamente con `python main.py`.
La aplicación hace pruebas sobre la imagen seleccionada sin sobrescribir el estudio.

Los diagramas SVG en `docs/` se generan a partir de los archivos DOT editables
(con Graphviz, que no es necesario para utilizar la aplicación).

## Verificar desde Enterprise (UCN)

Activa el entorno Python utilizado durante el laboratorio y, desde la raíz del
repositorio, ejecuta:

```bash
python -m unittest discover -s tests -v
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Si ya se dispone del entorno original, no hace falta reinstalar los paquetes.
En otro entorno compatible, instalar con `python -m pip install -r requirements.txt`.
Se eliminó la referencia a una ruta absoluta de Conda en el archivo de dependencias.

Para visualizar desde Windows por PuTTY, conserva el túnel SSH local desde 8501
hacia 127.0.0.1:8501 y abre http://localhost:8501. El puerto debe coincidir con
el de tu sesión y estar libre en el servidor; si se utiliza otro, cambia ambos.
