from __future__ import annotations

from sorting.base import BaseSortingAlgorithm
from utils.counters import OperationCounters


class QuickSort(BaseSortingAlgorithm):
    name = "quick_sort"

    def _sort_impl(
        self,
        data: list[int],
        counters: OperationCounters,
    ) -> list[int]:
        if data:
            self._quicksort(data, 0, len(data) - 1, 1, counters)
        return data

    def _quicksort(
        self,
        data: list[int],
        low: int,
        high: int,
        depth: int,
        counters: OperationCounters,
    ) -> None:
        counters.update_recursion_depth(depth)

        if low >= high:
            return

        pivot_index = self._partition(data, low, high, counters)
        self._quicksort(data, low, pivot_index - 1, depth + 1, counters)
        self._quicksort(data, pivot_index + 1, high, depth + 1, counters)

    def _partition(
        self,
        data: list[int],
        low: int,
        high: int,
        counters: OperationCounters,
    ) -> int:
        middle = (low + high) // 2

        if middle != high:
            data[middle], data[high] = data[high], data[middle]
            counters.increment_swaps()

        pivot = data[high]
        smaller_index = low

        for current_index in range(low, high):
            counters.increment_comparisons()
            if data[current_index] <= pivot:
                if current_index != smaller_index:
                    data[current_index], data[smaller_index] = (
                        data[smaller_index],
                        data[current_index],
                    )
                    counters.increment_swaps()
                smaller_index += 1

        if smaller_index != high:
            data[smaller_index], data[high] = data[high], data[smaller_index]
            counters.increment_swaps()

        return smaller_index
