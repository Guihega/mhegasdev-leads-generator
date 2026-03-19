import subprocess
import time

# ==============================
# CONFIGURACIÓN
# ==============================

ciudades = [
    "Puebla",
    "CDMX",
    "Guadalajara",
    "Monterrey",
    "Querétaro",
]

categorias = [
    "dentistas"
]

# delay entre ejecuciones (evitar bloqueo de Google)
DELAY = 10


# ==============================
# EJECUCIÓN MASIVA
# ==============================

def ejecutar():

    total = len(ciudades) * len(categorias)
    contador = 1

    for ciudad in ciudades:
        for categoria in categorias:

            query = f"{categoria} en {ciudad}"

            print("\n" + "="*50)
            print(f"🚀 [{contador}/{total}] Ejecutando: {query}")
            print("="*50)

            try:
                subprocess.run(
                    [
                        "python",
                        "-m",
                        "src.main",
                        "--ciudad", ciudad,
                        "--categoria", categoria
                    ],
                    check=True
                )

            except subprocess.CalledProcessError:
                print(f"❌ Error en: {query}")

            contador += 1

            print(f"⏳ Esperando {DELAY}s...\n")
            time.sleep(DELAY)


if __name__ == "__main__":
    ejecutar()