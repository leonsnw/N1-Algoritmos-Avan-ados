from __future__ import annotations

from sorting.base import BaseSortingAlgorithm
from utils.counters import OperationCounters


class InsertionSort(BaseSortingAlgorithm):
    name = "insertion_sort"

    def _sort_impl(
        self,
        data: list[int],
        counters: OperationCounters,
    ) -> list[int]:
        for index in range(1, len(data)):
            key = data[index]
            scan = index - 1

            while scan >= 0:
                counters.increment_comparisons()
                if data[scan] <= key:
                    break

                data[scan + 1] = data[scan]
                counters.increment_swaps()
                scan -= 1

            if scan + 1 != index:
                data[scan + 1] = key
                counters.increment_swaps()

        return data
