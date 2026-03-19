import re

def limpiar_texto(texto):
    if not texto:
        return None

    texto = str(texto)

    # eliminar caracteres privados unicode (como  re.sub(r'[\ue000-\uf8ff]', '', texto)

    # quitar saltos de línea
    texto = texto.replace("\n", " ").strip()

    # espacios múltiples
    texto = re.sub(r'\s+', ' ', texto)

    return texto if texto else None


def limpiar_rating(texto):
    if not texto:
        return None

    texto = texto.lower()

    if "estrella" not in texto:
        return None

    return texto


def normalizar_telefono(telefono):
    if not telefono:
        return None

    telefono = str(telefono)

    # quitar todo lo que no sea número
    numeros = re.sub(r'\D', '', telefono)

    # México: 10 dígitos
    if len(numeros) == 10:
        return f"+52{numeros}"

    # ya viene con 52
    if len(numeros) == 12 and numeros.startswith("52"):
        return f"+{numeros}"

    # fallback
    if len(numeros) >= 8:
        return numeros

    return None


def limpiar_direccion(texto):
    if not texto:
        return None

    texto = limpiar_texto(texto)

    # quitar frases comunes de Maps
    texto = texto.replace("Cómo llegar", "").strip()

    return texto