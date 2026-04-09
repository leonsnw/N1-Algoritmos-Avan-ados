from __future__ import annotations

from sorting.base import BaseSortingAlgorithm
from utils.counters import OperationCounters


class MergeSort(BaseSortingAlgorithm):
    name = "merge_sort"

    def _sort_impl(
        self,
        data: list[int],
        counters: OperationCounters,
    ) -> list[int]:
        return self._merge_sort(data, counters)

    def _merge_sort(
        self,
        data: list[int],
        counters: OperationCounters,
    ) -> list[int]:
        if len(data) <= 1:
            return data[:]

        middle = len(data) // 2
        left_half = self._merge_sort(data[:middle], counters)
        right_half = self._merge_sort(data[middle:], counters)

        return self._merge(left_half, right_half, counters)

    def _merge(
        self,
        left_half: list[int],
        right_half: list[int],
        counters: OperationCounters,
    ) -> list[int]:
        merged: list[int] = []
        left_index = 0
        right_index = 0

        while left_index < len(left_half) and right_index < len(right_half):
            counters.increment_comparisons()
            if left_half[left_index] <= right_half[right_index]:
                merged.append(left_half[left_index])
                left_index += 1
            else:
                merged.append(right_half[right_index])
                right_index += 1
            counters.increment_swaps()

        while left_index < len(left_half):
            merged.append(left_half[left_index])
            left_index += 1
            counters.increment_swaps()

        while right_index < len(right_half):
            merged.append(right_half[right_index])
            right_index += 1
            counters.increment_swaps()

        return merged
