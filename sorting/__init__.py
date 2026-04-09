from __future__ import annotations

from .insertion_sort import InsertionSort
from .mergesort import MergeSort
from .quicksort import QuickSort

AVAILABLE_ALGORITHMS = {
    InsertionSort.name: InsertionSort,
    MergeSort.name: MergeSort,
    QuickSort.name: QuickSort,
}


def build_algorithms(selected_names: list[str] | None = None):
    names = selected_names or list(AVAILABLE_ALGORITHMS.keys())
    invalid_names = [name for name in names if name not in AVAILABLE_ALGORITHMS]

    if invalid_names:
        valid_names = ", ".join(AVAILABLE_ALGORITHMS.keys())
        invalid_display = ", ".join(invalid_names)
        raise ValueError(
            f"Algoritmos inválidos: {invalid_display}. "
            f"Escolha entre: {valid_names}."
        )

    return [AVAILABLE_ALGORITHMS[name]() for name in names]
