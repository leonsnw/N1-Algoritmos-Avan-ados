from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from utils.data_generator import dataset_filename


@dataclass(frozen=True, slots=True)
class DatasetPayload:
    file_path: Path
    dataset_name: str
    size: int
    base_seed: int
    effective_seed: int
    min_value: int
    max_value: int
    generated_at: str
    data: list[int]


def load_dataset(dataset_file: Path) -> DatasetPayload:
    with dataset_file.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    data = payload["data"]
    if payload["size"] != len(data):
        raise ValueError(
            f"O arquivo {dataset_file.name} declara tamanho {payload['size']}, "
            f"mas possui {len(data)} itens."
        )

    if any(not isinstance(item, int) for item in data):
        raise ValueError(f"O dataset {dataset_file.name} possui valores não inteiros.")

    return DatasetPayload(
        file_path=dataset_file,
        dataset_name=payload["dataset_name"],
        size=payload["size"],
        base_seed=payload["base_seed"],
        effective_seed=payload["effective_seed"],
        min_value=payload["min_value"],
        max_value=payload["max_value"],
        generated_at=payload["generated_at"],
        data=data,
    )


def load_dataset_values(dataset_file: Path) -> list[int]:
    return load_dataset(dataset_file).data


def resolve_dataset_files(dataset_dir: Path, sizes: list[int]) -> list[Path]:
    dataset_dir.mkdir(parents=True, exist_ok=True)
    resolved_files = [dataset_dir / dataset_filename(size) for size in sizes]

    missing_files = [file.name for file in resolved_files if not file.exists()]
    if missing_files:
        missing_display = ", ".join(missing_files)
        raise FileNotFoundError(
            f"Os seguintes datasets não foram encontrados: {missing_display}."
        )

    return resolved_files
