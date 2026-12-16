import io
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.aplicacion import (cargar_bytes, procesar, recomendar, recuperar_npz,
                            tabla_candidatos, comparar, png_bytes)

RAIZ = Path(__file__).resolve().parents[1]

class PruebasAplicacion(unittest.TestCase):
    def setUp(self):
        contenido = (RAIZ/"datos"/"originales"/"astronaut.png").read_bytes()
        self.original = cargar_bytes(contenido)
        self.tamano = len(contenido)

    def test_manual_tres_metodos(self):
        for metodo,p in [("PCA",5),("JPEG",60),("WebP",60)]:
            with self.subTest(metodo=metodo):
                r = procesar(self.original,self.tamano,metodo,p)
                m = r["metricas"]
                self.assertEqual(r["reconstruida"].shape,self.original.shape)
                self.assertEqual(len(r["archivo"]),m["Bytes_comprimido"])
                self.assertAlmostEqual(m["Ahorro_porcentaje"],100*(1-len(r["archivo"])/self.tamano))
                self.assertTrue(-1 <= m["SSIM"] <= 1)
                if metodo=="PCA":
                    np.testing.assert_array_equal(recuperar_npz(r["archivo"]),r["reconstruida"])
                else:
                    with Image.open(io.BytesIO(r["archivo"])) as recolor:
                        np.testing.assert_array_equal(np.array(recolor.convert("RGB")),r["reconstruida"])
                self.assertTrue(png_bytes(r["reconstruida"]).startswith(b"\x89PNG"))

    def test_limite_y_recomendacion(self):
        imagen=self.original[::4,::4,:].copy()
        candidatos=comparar(imagen,len(png_bytes(imagen)))
        self.assertEqual(len(candidatos),15)
        limite=min(c["metricas"]["Bytes_comprimido"] for c in candidatos)
        self.assertIsNone(recomendar(candidatos,limite-1))
        for presupuesto in (limite,limite*3,10**7):
            elegido=recomendar(candidatos,presupuesto)
            m=elegido["metricas"]
            self.assertLessEqual(m["Bytes_comprimido"],presupuesto)
            self.assertEqual(m["SSIM"],max(c["metricas"]["SSIM"] for c in candidatos
                                         if c["metricas"]["Bytes_comprimido"]<=presupuesto))
        t=tabla_candidatos(candidatos,limite)
        self.assertEqual(t["Cumple límite"].sum(),sum(c["metricas"]["Bytes_comprimido"]<=limite for c in candidatos))

    def test_archivos_invalidos(self):
        with self.assertRaises(ValueError):
            cargar_bytes(png_bytes(np.zeros((4,4,3),dtype=np.uint8)))
        with self.assertRaises(Exception):
            recuperar_npz(b"esto no es un archivo npz")

if __name__=="__main__":
    unittest.main()
