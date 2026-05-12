from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlretrieve
from zipfile import ZipFile

MOVIELENS_SMALL_URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"


def download_zip(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"Descargando: {url}")
    urlretrieve(url, destination)
    print(f"Archivo descargado en: {destination}")


def extract_csv_files(zip_path: Path, output_dir: Path) -> list[Path]:
    extracted_csvs: list[Path] = []

    with ZipFile(zip_path, "r") as archive:
        csv_members = [m for m in archive.namelist() if m.lower().endswith(".csv")]
        if not csv_members:
            raise RuntimeError("El ZIP no contiene archivos CSV.")

        output_dir.mkdir(parents=True, exist_ok=True)

        for member in csv_members:
            filename = Path(member).name
            target_path = output_dir / filename

            with archive.open(member) as src, open(target_path, "wb") as dst:
                shutil.copyfileobj(src, dst)

            extracted_csvs.append(target_path)

    return extracted_csvs


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Descarga y extrae los CSV de MovieLens (version pequeña: ml-latest-small)."
    )
    parser.add_argument(
        "--url",
        default=MOVIELENS_SMALL_URL,
        help="URL del dataset ZIP de MovieLens.",
    )
    parser.add_argument(
        "--output",
        default=str(Path(__file__).resolve().parent / "ml-latest-small"),
        help="Directorio donde se guardaran los CSV extraidos.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Si se indica, elimina los CSV existentes y vuelve a descargarlos.",
    )

    args = parser.parse_args()
    output_dir = Path(args.output).resolve()

    if args.force and output_dir.exists():
        for csv_file in output_dir.glob("*.csv"):
            csv_file.unlink()

    existing_csvs = list(output_dir.glob("*.csv")) if output_dir.exists() else []
    if existing_csvs and not args.force:
        print(f"Ya existen {len(existing_csvs)} CSV en: {output_dir}")
        print("Usa --force para volver a descargarlos.")
        return

    with NamedTemporaryFile(suffix=".zip", delete=False) as temp_file:
        temp_zip = Path(temp_file.name)

    try:
        download_zip(args.url, temp_zip)
        extracted = extract_csv_files(temp_zip, output_dir)
        print(f"CSV extraidos en: {output_dir}")
        print(f"Total de archivos: {len(extracted)}")
    finally:
        temp_zip.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
