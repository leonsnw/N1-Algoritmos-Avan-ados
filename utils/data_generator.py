from __future__ import annotations

import json
import random
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DATASET_SIZES = [1000, 5000, 10000, 50000]
DEFAULT_BASE_SEED = 20260401
DEFAULT_MIN_VALUE = 0
DEFAULT_MAX_VALUE = 1_000_000


@dataclass(frozen=True, slots=True)
class DatasetMetadata:
    dataset_name: str
    file_name: str
    size: int
    base_seed: int
    effective_seed: int
    min_value: int
    max_value: int
    generated_at: str


def dataset_filename(size: int) -> str:
    return f"dataset_{size}.json"


def build_dataset(
    size: int,
    base_seed: int = DEFAULT_BASE_SEED,
    min_value: int = DEFAULT_MIN_VALUE,
    max_value: int = DEFAULT_MAX_VALUE,
) -> tuple[list[int], int]:
    effective_seed = base_seed + size
    random_generator = random.Random(effective_seed)
    dataset = [random_generator.randint(min_value, max_value) for _ in range(size)]
    return dataset, effective_seed


def generate_datasets(
    output_dir: Path,
    manifest_dir: Path,
    sizes: list[int] | None = None,
    base_seed: int = DEFAULT_BASE_SEED,
    overwrite: bool = False,
    min_value: int = DEFAULT_MIN_VALUE,
    max_value: int = DEFAULT_MAX_VALUE,
) -> list[DatasetMetadata]:
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    metadata_list: list[DatasetMetadata] = []
    requested_sizes = sizes or DEFAULT_DATASET_SIZES

    for size in requested_sizes:
        file_name = dataset_filename(size)
        file_path = output_dir / file_name

        if file_path.exists() and not overwrite:
            payload = _load_dataset_payload(file_path)
            metadata_list.append(
                DatasetMetadata(
                    dataset_name=payload["dataset_name"],
                    file_name=file_name,
                    size=payload["size"],
                    base_seed=payload["base_seed"],
                    effective_seed=payload["effective_seed"],
                    min_value=payload["min_value"],
                    max_value=payload["max_value"],
                    generated_at=payload["generated_at"],
                )
            )
            continue

        data, effective_seed = build_dataset(size, base_seed, min_value, max_value)
        generated_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "dataset_name": f"dataset_{size}",
            "size": size,
            "base_seed": base_seed,
            "effective_seed": effective_seed,
            "min_value": min_value,
            "max_value": max_value,
            "generated_at": generated_at,
            "data": data,
        }

        with file_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False)

        metadata_list.append(
            DatasetMetadata(
                dataset_name=payload["dataset_name"],
                file_name=file_name,
                size=size,
                base_seed=base_seed,
                effective_seed=effective_seed,
                min_value=min_value,
                max_value=max_value,
                generated_at=generated_at,
            )
        )

    manifest_path = manifest_dir / "dataset_manifest.json"
    manifest_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "datasets": [asdict(item) for item in metadata_list],
    }
    with manifest_path.open("w", encoding="utf-8") as file:
        json.dump(manifest_payload, file, indent=2, ensure_ascii=False)

    return metadata_list


def _load_dataset_payload(dataset_file: Path) -> dict:
    with dataset_file.open("r", encoding="utf-8") as file:
        return json.load(file)
