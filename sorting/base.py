from __future__ import annotations

from abc import ABC, abstractmethod
from time import perf_counter_ns
from typing import Any

from utils.counters import OperationCounters, is_sorted

SortResult = dict[str, Any]


class BaseSortingAlgorithm(ABC):
    name = "base_sort"

    def sort(self, data: list[int]) -> SortResult:
        input_size = len(data)
        counters = OperationCounters()

        start_time_ns = perf_counter_ns()
        sorted_data = self._sort_impl(data, counters)
        execution_time_ms = (perf_counter_ns() - start_time_ns) / 1_000_000

        if len(sorted_data) != input_size:
            raise ValueError(
                f"{self.name} retornou uma lista com tamanho diferente "
                f"do dataset original."
            )

        if not is_sorted(sorted_data):
            raise ValueError(
                f"{self.name} produziu uma saída inválida: o vetor final não está ordenado."
            )

        return {
            "sorted_data": sorted_data,
            "execution_time_ms": execution_time_ms,
            "comparisons": counters.comparisons,
            "swaps": counters.swaps,
            "recursion_depth_max": counters.recursion_depth_max,
            "algorithm_name": self.name,
            "input_size": input_size,
        }

    @abstractmethod
    def _sort_impl(
        self,
        data: list[int],
        counters: OperationCounters,
    ) -> list[int]:
        raise NotImplementedError
