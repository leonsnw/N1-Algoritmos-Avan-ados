from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class OperationCounters:
    comparisons: int = 0
    swaps: int = 0
    recursion_depth_max: int = 0

    def increment_comparisons(self, amount: int = 1) -> None:
        self.comparisons += amount

    def increment_swaps(self, amount: int = 1) -> None:
        self.swaps += amount

    def update_recursion_depth(self, depth: int) -> None:
        if depth > self.recursion_depth_max:
            self.recursion_depth_max = depth


def is_sorted(data: list[int]) -> bool:
    return all(data[index] <= data[index + 1] for index in range(len(data) - 1))
