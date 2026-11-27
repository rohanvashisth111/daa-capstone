"""Road network and graph algorithms: Dijkstra, Floyd-Warshall, Prim's MST."""
from __future__ import annotations
import heapq
import math

INF = float("inf")


class RoadNetwork:
    """Undirected weighted graph. Node ids are ints with (x, y) coordinates in km."""

    def __init__(self) -> None:
        self.coords: dict[int, tuple[float, float]] = {}
        self.names: dict[int, str] = {}
        self.adj: dict[int, list[tuple[int, float]]] = {}

    def add_node(self, node: int, x: float, y: float, name: str | None = None) -> None:
        self.coords[node] = (x, y)
        self.names[node] = name or f"N{node}"
        self.adj.setdefault(node, [])

    def add_edge(self, u: int, v: int, w: float | None = None) -> None:
        if w is None:
            (x1, y1), (x2, y2) = self.coords[u], self.coords[v]
            w = math.hypot(x1 - x2, y1 - y2)
        self.adj[u].append((v, w))
        self.adj[v].append((u, w))

    @property
    def nodes(self) -> list[int]:
        return sorted(self.coords)

    def edges(self) -> list[tuple[int, int, float]]:
        seen, out = set(), []
        for u, nbrs in self.adj.items():
            for v, w in nbrs:
                if (v, u) not in seen:
                    seen.add((u, v))
                    out.append((u, v, w))
        return out

    def is_connected(self) -> bool:
        if not self.coords:
            return True
        start = next(iter(self.coords))
        seen, stack = {start}, [start]
        while stack:
            u = stack.pop()
            for v, _ in self.adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        return len(seen) == len(self.coords)


def dijkstra(net: RoadNetwork, src: int):
    """Single-source shortest paths with a binary heap. O((V+E) log V)."""
    dist = {n: INF for n in net.coords}
    prev: dict[int, int | None] = {n: None for n in net.coords}
    dist[src] = 0.0
    heap = [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue  # stale entry
        for v, w in net.adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def reconstruct_path(prev: dict, src: int, dst: int) -> list[int]:
    path, cur = [], dst
    while cur is not None:
        path.append(cur)
        if cur == src:
            break
        cur = prev[cur]
    path.reverse()
    if not path or path[0] != src:
        raise ValueError(f"no path from {src} to {dst}")
    return path


def floyd_warshall(net: RoadNetwork):
    """All-pairs shortest paths, O(V^3). Used to cross-check Dijkstra."""
    nodes = net.nodes
    idx = {n: i for i, n in enumerate(nodes)}
    n = len(nodes)
    d = [[INF] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0.0
    for u, v, w in net.edges():
        i, j = idx[u], idx[v]
        d[i][j] = min(d[i][j], w)
        d[j][i] = min(d[j][i], w)
    for k in range(n):
        dk = d[k]
        for i in range(n):
            dik = d[i][k]
            if dik == INF:
                continue
            di = d[i]
            for j in range(n):
                if dik + dk[j] < di[j]:
                    di[j] = dik + dk[j]
    return nodes, d


def distance_matrix(net: RoadNetwork, nodes: list[int]):
    """Metric closure over `nodes`: D[i][j] = shortest road distance.

    Returns (D, prevs) where prevs[i] is the Dijkstra predecessor map from nodes[i],
    used later to expand a stop-to-stop hop into the real road path.
    Shortest-path distances satisfy the triangle inequality, which is what makes
    the MST 2-approximation guarantee valid.
    """
    D, prevs = [], []
    for s in nodes:
        dist, prev = dijkstra(net, s)
        D.append([dist[t] for t in nodes])
        prevs.append(prev)
    return D, prevs


def prim_mst(D: list[list[float]]):
    """Prim's algorithm on a dense matrix, O(n^2). Returns (edges, total_weight)."""
    n = len(D)
    if n == 0:
        return [], 0.0
    in_tree = [False] * n
    best = [INF] * n
    parent = [-1] * n
    best[0] = 0.0
    edges, total = [], 0.0
    for _ in range(n):
        u = min((i for i in range(n) if not in_tree[i]), key=lambda i: best[i])
        in_tree[u] = True
        if parent[u] >= 0:
            edges.append((parent[u], u, D[parent[u]][u]))
            total += D[parent[u]][u]
        for v in range(n):
            if not in_tree[v] and D[u][v] < best[v]:
                best[v] = D[u][v]
                parent[v] = u
    return edges, total
