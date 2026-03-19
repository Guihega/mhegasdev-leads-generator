from playwright.sync_api import sync_playwright
from src.core.cleaner import limpiar_texto, limpiar_rating, limpiar_direccion
from src.core.exporter import guardar_excel
from src.core.cleaner import normalizar_telefono
import time


def encontrar_input_busqueda(page):
    posibles = [
        page.locator('input#searchboxinput'),
        page.locator('input[aria-label="Buscar en Google Maps"]'),
        page.locator('input[aria-label="Search Google Maps"]'),
        page.locator('input')
    ]

    for locator in posibles:
        try:
            locator.first.wait_for(timeout=5000)
            print("✅ Input encontrado")
            return locator.first
        except:
            continue

    raise Exception("❌ No se encontró el input de búsqueda")


def buscar_en_maps(query: str, ciudad: str, categoria: str):

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)

        context = browser.new_context(
            locale="es-MX",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
        )

        page = context.new_page()

        print(f"🔎 Buscando: {query}")

        try:
            page.goto(
                "https://www.google.com/maps",
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(5000)

        except Exception as e:
            print(f"❌ Error al cargar Maps: {e}")
            browser.close()
            return

        page.wait_for_timeout(3000)

        input_box = encontrar_input_busqueda(page)

        input_box.click()
        input_box.fill(query)
        page.keyboard.press("Enter")

        page.wait_for_timeout(5000)
        print("✅ Resultados cargados")

        hacer_scroll_resultados(page, max_scrolls=25)

        negocios = extraer_negocios(page)

        print(f"\n📊 Extraídos (raw): {len(negocios)}")

        # ================================
        # 🔥 LIMPIEZA + FILTRO + DEDUP
        # ================================

        print("🧹 Limpiando datos...")

        negocios_limpios = []

        for n in negocios:
            telefono_norm = normalizar_telefono(n["telefono"])

            limpio = {
                "nombre": limpiar_texto(n["nombre"]),
                "telefono": telefono_norm,
                "direccion": limpiar_direccion(n["direccion"]),
                "rating": limpiar_rating(n["rating"]),
                "whatsapp": f"https://wa.me/{telefono_norm[1:]}" if telefono_norm and str(telefono_norm).startswith("+") else None,
                "ciudad": ciudad,
                "mensaje_sugerido": (
                    f"Hola, buen día. Vi su negocio en Google Maps y me gustaría presentarle "
                    f"una propuesta para ayudarle a conseguir más clientes. ¿Puedo compartirle información?"
                )
            }

            if es_negocio_valido(limpio):
                negocios_limpios.append(limpio)

        # 🔥 eliminar duplicados
        negocios_unicos = []
        vistos = set()

        for n in negocios_limpios:
            clave = (
                n["telefono"]
                if n["telefono"]
                else (n["nombre"] or "").lower().replace(" ", "")
            )

            if clave not in vistos:
                vistos.add(clave)
                negocios_unicos.append(n)

        negocios_finales = negocios_unicos

        print(f"✅ Negocios finales limpios: {len(negocios_finales)}")

        #guardar_csv(negocios_finales, ciudad=ciudad, categoria=categoria)
        guardar_excel(negocios_finales, ciudad=ciudad, categoria=categoria)

        print("📦 Proceso completado")

        input("Presiona ENTER para cerrar...")
        browser.close()


def extraer_negocios(page):

    print("🔎 Extrayendo negocios...")

    tarjetas = page.locator('div[role="article"]')

    total = tarjetas.count()
    print(f"📦 Tarjetas detectadas: {total}")

    negocios = []

    for i in range(total):
        try:
            tarjeta = tarjetas.nth(i)

            texto = tarjeta.inner_text(timeout=5000)
            lineas = texto.split("\n")

            if not lineas:
                continue

            nombre = lineas[0].strip()

            if "Patrocinado" in nombre:
                continue

            if len(nombre) < 5:
                continue

            tarjeta.scroll_into_view_if_needed()
            tarjeta.click(timeout=3000)

            page.wait_for_timeout(800)

            detalle = extraer_detalle_negocio(page)

            negocio = {
                "nombre": nombre,
                "telefono": detalle["telefono"],
                "direccion": detalle["direccion"],
                "rating": detalle["rating"]
            }

            negocios.append(negocio)

            print(f"✔ {len(negocios)}: {negocio['nombre']}")

        except Exception as e:
            print(f"⚠ Error en tarjeta {i}: {str(e)[:80]}")
            continue

    return negocios


def extraer_detalle_negocio(page):

    detalle = {
        "telefono": None,
        "direccion": None,
        "rating": None
    }

    try:
        try:
            page.wait_for_selector('div[role="main"]', timeout=5000)
        except:
            pass

        page.wait_for_timeout(800)
        
        # 🔥 Teléfono
        try:
            telefono = page.locator('button[data-item-id*="phone"]').first.inner_text(timeout=2000)
            detalle["telefono"] = telefono
        except:
            pass

        # 🔥 Dirección
        try:
            direccion = page.locator('button[data-item-id="address"]').first.inner_text(timeout=2000)
            detalle["direccion"] = direccion
        except:
            pass

        # 🔥 Rating limpio
        try:
            elementos = page.locator('div[role="img"]')
            rating = None

            for i in range(elementos.count()):
                label = elementos.nth(i).get_attribute("aria-label")

                if label and "estrella" in label.lower():
                    rating = label
                    break

            detalle["rating"] = rating
        except:
            pass

    except Exception as e:
        print(f"⚠ Error extrayendo detalle: {str(e)[:80]}")

    return detalle


def hacer_scroll_resultados(page, max_scrolls=20):

    print("🔄 Iniciando scroll inteligente...")

    scroll_container = page.locator('div[role="feed"]')

    ultimo_total = 0

    for i in range(max_scrolls):

        try:
            tarjetas = page.locator('div[role="article"]')
            total_actual = tarjetas.count()

            print(f"📊 Resultados actuales: {total_actual}")

            if total_actual == ultimo_total:
                print("⛔ No se cargaron más resultados, deteniendo scroll")
                break

            ultimo_total = total_actual

            scroll_container.evaluate("el => el.scrollBy(0, 2000)")

            time.sleep(2)

        except Exception as e:
            print(f"⚠ Error en scroll: {e}")
            break

    print("✅ Scroll finalizado")


def es_negocio_valido(n):
    if not n["nombre"] or len(n["nombre"]) < 4:
        return False

    if not n["telefono"]:
        return False

    return True