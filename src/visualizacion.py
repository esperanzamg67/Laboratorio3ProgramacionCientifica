import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from pathlib import Path


def generar_graficos():

    datos = pd.read_csv("resultados/experimentos.csv")

    carpeta = Path("graficos")
    carpeta.mkdir(exist_ok=True)

    colores = {
        "PCA": "#4472C4",
        "JPEG": "#ED7D31",
        "WebP": "#70AD47"
    }

    metricas = {
        "Ahorro_porcentaje": "Ahorro de almacenamiento (%)",
        "PSNR": "PSNR (dB)",
        "SSIM": "Similitud estructural",
        "MSE": "Error cuadratico medio",
        "Tiempo_compresion": "Tiempo de compresion (s)"
    }

    for metrica, titulo in metricas.items():

        resumen = datos.groupby("Metodo")[metrica].mean()

        fig, ax = plt.subplots(figsize=(8, 5))

        barras = ax.bar(
            resumen.index,
            resumen.values,
            color=[colores[m] for m in resumen.index]
        )

        ax.set_title(titulo)
        ax.set_xlabel("Metodo de compresion")
        ax.set_ylabel(titulo)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.grid(axis="y", alpha=0.3)
        ax.bar_label(barras, fmt="%.4g", padding=3)
        ax.margins(y=0.15)

        fig.tight_layout()

        fig.savefig(
            carpeta / f"{metrica}.png",
            dpi=300
        )

        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6))

    for metodo, grupo in datos.groupby("Metodo"):

        ax.scatter(
            grupo["Ahorro_porcentaje"],
            grupo["SSIM"],
            label=metodo,
            color=colores[metodo],
            alpha=0.7
        )

    ax.set_title("Calidad frente al ahorro de espacio")
    ax.set_xlabel("Ahorro de almacenamiento (%)")
    ax.set_ylabel("SSIM")
    ax.set_xscale("symlog", linthresh=100)
    ax.legend()
    ax.grid(alpha=0.3)

    fig.tight_layout()

    fig.savefig(
        carpeta / "calidad_vs_ahorro.png",
        dpi=300
    )

    plt.close(fig)

    print("6 graficos generados correctamente")


if __name__ == "__main__":
    generar_graficos()
