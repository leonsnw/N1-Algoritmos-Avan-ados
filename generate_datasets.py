from __future__ import annotations

import argparse
from pathlib import Path

from utils.data_generator import (
    DEFAULT_BASE_SEED,
    DEFAULT_DATASET_SIZES,
    generate_datasets,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera datasets reprodutíveis para os experimentos de ordenação."
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=DEFAULT_DATASET_SIZES,
        help="Tamanhos dos datasets a gerar.",
    )
    parser.add_argument(
        "--base-seed",
        type=int,
        default=DEFAULT_BASE_SEED,
        help="Seed base usada para derivar os datasets.",
    )
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=Path("datasets"),
        help="Diretório onde os datasets JSON serão salvos.",
    )
    parser.add_argument(
        "--manifest-dir",
        type=Path,
        default=Path("data"),
        help="Diretório onde o manifesto dos datasets será salvo.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Sobrescreve datasets já existentes.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    metadata = generate_datasets(
        output_dir=args.dataset_dir,
        manifest_dir=args.manifest_dir,
        sizes=args.sizes,
        base_seed=args.base_seed,
        overwrite=args.overwrite,
    )

    print("Datasets disponíveis:")
    for item in metadata:
        print(
            f"- {item.file_name} | size={item.size} | "
            f"effective_seed={item.effective_seed}"
        )

    print(f"Manifesto atualizado em: {args.manifest_dir / 'dataset_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
