from collections import deque


class Grafo:
    def __init__(self):
        self.nos = {}
        self.adj = {}

    def add_no(self, id_, tipo, nome=""):
        self.nos.setdefault(id_, {"tipo": tipo, "nome": nome})
        self.adj.setdefault(id_, {})

    def add_aresta(self, a, b, tipo):
        self.adj[a][b] = tipo
        self.adj[b][a] = tipo

    def vizinhos(self, n, tipos=None):
        return [v for v, t in self.adj.get(n, {}).items() if tipos is None or t in tipos]

    def bfs(self, origem, tipos, max_dist):
        dist, fila = {origem: 0}, deque([origem])
        while fila:
            n = fila.popleft()
            if dist[n] >= max_dist:
                continue
            for v in self.vizinhos(n, tipos):
                if v not in dist:
                    dist[v] = dist[n] + 1
                    fila.append(v)
        return dist

    def caminho(self, origem, destino, tipos):
        pai, fila = {origem: None}, deque([origem])
        while fila:
            n = fila.popleft()
            if n == destino:
                c = []
                while n is not None:
                    c.append(n); n = pai[n]
                return c[::-1]
            for v in self.vizinhos(n, tipos):
                if v not in pai:
                    pai[v] = n; fila.append(v)
        return []
