from pathlib import Path
from time import perf_counter

from src.preprocesamiento import procesar_dataset
from src.experimentacion import ejecutar_experimentos
from src.visualizacion import generar_graficos


def main():

    inicio = perf_counter()

    for carpeta in ["datos/procesados", "modelos",
                    "resultados", "graficos"]:
        Path(carpeta).mkdir(parents=True, exist_ok=True)

    print("\n=== PIPELINE DE COMPRESION DE IMAGENES ===")

    print("\n1. Preprocesamiento de imagenes")
    procesar_dataset()

    print("\n2. Ejecucion de experimentos")
    ejecutar_experimentos()

    print("\n3. Generacion de graficos")
    generar_graficos()

    tiempo_total = perf_counter() - inicio

    print("\n=== PIPELINE FINALIZADO ===")
    print(f"Tiempo total: {tiempo_total:.2f} segundos")


if __name__ == "__main__":
    main()
