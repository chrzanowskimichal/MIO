"""Przewiduje cyfrę z PNG 8x8 przy użyciu zapisanego modelu (bez etykiety i uczenia).

Użycie: python predict.py ścieżka.png
"""

import argparse
import sys

import joblib

from digits import MODEL, load_image


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image", help="obraz PNG 8x8 w skali szarości")
    args = parser.parse_args()
    try:
        x = load_image(args.image)
        # joblib to pickle: wczytuj tylko własny, zaufany plik modelu.
        model = joblib.load(MODEL)["model"]
    except (OSError, ValueError) as e:
        sys.exit(f"Błąd: {e}")
    print(model.predict(x.reshape(1, -1))[0])


if __name__ == "__main__":
    main()
