"""Intelligent courier planning prototype.

Pipeline: sorting -> knapsack DP -> bin packing (FFD) -> graph algorithms
(Dijkstra, Prim MST) -> TSP (Held-Karp DP / MST 2-approximation / 2-opt)
-> LIFO cargo layout.
"""
__version__ = "1.0.0"
