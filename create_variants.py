#!/usr/bin/env python3
"""Create image-composite variants from user-specified regions."""

import argparse
import itertools
import os
import re
import tempfile
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gabungkan area gambar asli dengan gambar hasil pemrosesan."
    )
    parser.add_argument("original", type=Path, help="Gambar asli.")
    parser.add_argument("processed", type=Path, help="Gambar hasil pemrosesan.")
    parser.add_argument("output", type=Path, help="File ZIP baru yang akan dibuat.")
    parser.add_argument(
        "--region",
        nargs=5,
        action="append",
        required=True,
        metavar=("NAMA", "KIRI", "ATAS", "KANAN", "BAWAH"),
        help="Area gambar asli dalam piksel; dapat diberikan berulang kali.",
    )
    parser.add_argument(
        "--always",
        action="append",
        default=[],
        metavar="NAMA",
        help="Area yang disertakan pada setiap variasi; dapat diberikan berulang kali.",
    )
    parser.add_argument(
        "--count", type=int, default=10, help="Jumlah variasi (default: 10)."
    )
    return parser.parse_args()


def load_image(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert("RGBA")


def create_variants(args: argparse.Namespace) -> None:
    if args.output.suffix.lower() != ".zip":
        raise ValueError("File keluaran harus memiliki ekstensi .zip.")
    if args.output.resolve() in (args.original.resolve(), args.processed.resolve()):
        raise ValueError("File keluaran tidak boleh menimpa gambar masukan.")
    if args.output.exists():
        raise FileExistsError(f"File keluaran sudah ada: {args.output}")
    if args.count < 1:
        raise ValueError("Jumlah variasi harus minimal 1.")

    original = load_image(args.original)
    processed = load_image(args.processed)
    if original.size != processed.size:
        raise ValueError("Dimensi kedua gambar harus sama setelah orientasi EXIF diterapkan.")

    regions: dict[str, tuple[int, int, int, int]] = {}
    for name, *coordinates in args.region:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or name in regions:
            raise ValueError(f"Nama area tidak valid atau duplikat: {name}")
        try:
            left, top, right, bottom = map(int, coordinates)
        except ValueError as exc:
            raise ValueError(f"Koordinat area {name} harus berupa bilangan bulat.") from exc
        if not (0 <= left < right <= original.width and 0 <= top < bottom <= original.height):
            raise ValueError(f"Area {name} berada di luar batas gambar atau kosong.")
        regions[name] = (left, top, right, bottom)

    if len(set(args.always)) != len(args.always) or any(
        name not in regions for name in args.always
    ):
        raise ValueError("Area --always harus unik dan sudah didefinisikan dengan --region.")
    optional = [name for name in regions if name not in args.always]
    total = 2 ** len(optional)
    if args.count > total:
        raise ValueError(
            f"Hanya ada {total} kombinasi area; kurangi --count atau tambah area opsional."
        )
    choices = (
        selection
        for size in range(len(optional) + 1)
        for selection in itertools.combinations(optional, size)
    )
    descriptions = [
        "Area yang dicantumkan dikembalikan dari gambar asli.",
        "Area lainnya berasal dari gambar hasil pemrosesan.",
        "Variasi ini tidak mendeteksi SynthID dan tidak menjamin penanda hilang.",
        "Teks di area yang tidak dicantumkan dapat berbeda dari gambar asli.",
        "",
    ]

    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp_dir:
        temporary = Path(temp_dir) / "variants.zip"
        with ZipFile(temporary, "x", compression=ZIP_DEFLATED) as archive:
            for number, choice in enumerate(itertools.islice(choices, args.count), start=1):
                selected = (*args.always, *choice)
                mask = Image.new("L", original.size, 0)
                draw = ImageDraw.Draw(mask)
                for name in selected:
                    left, top, right, bottom = regions[name]
                    draw.rectangle((left, top, right - 1, bottom - 1), fill=255)
                mask = ImageChops.lighter(mask, mask.filter(ImageFilter.GaussianBlur(3)))
                result = Image.composite(original, processed, mask)
                png = BytesIO()
                result.save(png, format="PNG")
                filename = f"variasi-{number:02d}.png"
                archive.writestr(filename, png.getvalue())
                descriptions.append(f"{filename}: {', '.join(selected) or '(tidak ada)'}")
            archive.writestr("keterangan.txt", "\n".join(descriptions) + "\n")
        with ZipFile(temporary) as archive:
            bad_file = archive.testzip()
            if bad_file:
                raise ValueError(f"ZIP gagal diverifikasi: {bad_file}")
        os.link(temporary, args.output)


def main() -> None:
    args = parse_arguments()
    try:
        create_variants(args)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Gagal membuat variasi: {exc}") from exc
    print(f"Dibuat: {args.output} ({args.count} variasi).")


if __name__ == "__main__":
    main()
