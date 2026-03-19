import argparse
from src.scraper.maps import buscar_en_maps


def obtener_argumentos():
    parser = argparse.ArgumentParser(
        description="Mhega Business Lead Generator"
    )

    parser.add_argument(
        "--ciudad",
        required=True,
        help="Ciudad a buscar"
    )

    parser.add_argument(
        "--categoria",
        required=True,
        help="Tipo de negocio"
    )

    return parser.parse_args()


def main():
    args = obtener_argumentos()

    query = f"{args.categoria} en {args.ciudad}"

    buscar_en_maps(
        query=query,
        ciudad=args.ciudad,
        categoria=args.categoria
    )


if __name__ == "__main__":
    main()