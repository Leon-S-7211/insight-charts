"""Audit directed feedback separately from layout, labels and path ordering."""
from collections import Counter, defaultdict
from hashlib import sha256


def _components(out, inc):
    """Kosaraju's two traversals, with no recursion limit on long cycles."""
    seen, finish = set(), []
    for root in out:
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(out[root]))]
        while stack:
            u, children = stack[-1]
            for v in children:
                if v not in seen:
                    seen.add(v)
                    stack.append((v, iter(out[v])))
                    break
            else:
                finish.append(u)
                stack.pop()
    seen.clear()
    for root in reversed(finish):
        if root in seen:
            continue
        group = [root]
        seen.add(root)
        for u in group:
            for v in inc[u]:
                if v not in seen:
                    seen.add(v)
                    group.append(v)
        yield set(group)


def _distance(root, adj):
    dist, queue = {root: 0}, [root]
    for u in queue:
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


class _Graph:
    def __init__(self, hub, edges, order=()):
        self.edges = list(dict.fromkeys((a, b) for a, b in edges))
        vertices = dict.fromkeys([hub, *order])
        for a, b in self.edges:
            vertices[a] = vertices[b] = None
        self.out = {u: set() for u in vertices}
        self.inc = {u: set() for u in vertices}
        for a, b in self.edges:
            self.out[a].add(b)
            self.inc[b].add(a)

        # A driver can reach two points of a loop without being on any loop.
        # Only edges internal to a cyclic SCC contribute to the cycle rank.
        self.feedback, sizes = 0, {}
        for group in _components(self.out, self.inc):
            count = sum(v in group for u in group for v in self.out[u])
            if count:
                self.feedback += count - len(group) + 1
            sizes.update(dict.fromkeys(group, len(group)))
        self.on_cycle = {u: sizes[u] > 1 or u in self.out[u] for u in vertices}

        # Relabel by structural roles only. Directed distances distinguish all
        # positions of a long cycle through the hub in a single traversal.
        away, back = _distance(hub, self.out), _distance(hub, self.inc)
        seed = {u: (u == hub, sizes[u], u in self.out[u],
                    away.get(u, -1), back.get(u, -1)) for u in vertices}
        roles = seed
        # Bound refinement on nearly symmetric chains. Exact matching below
        # does not require the partition to have stabilized.
        for _ in range(max(16, len(vertices).bit_length())):
            palette = {role: i for i, role in enumerate(sorted(set(roles.values())))}
            self.color = c = {u: palette[roles[u]] for u in vertices}
            roles = {u: (c[u], tuple(sorted(c[v] for v in self.inc[u])),
                         tuple(sorted(c[v] for v in self.out[u]))) for u in vertices}
            if len(set(roles.values())) == len(palette):
                break
        self.profile = sorted((seed[u], roles[u]) for u in vertices)

    def traversal(self):
        """Try rare roles first, following directed arcs through symmetric runs."""
        counts = Counter(self.color.values())
        def key(u):
            return counts[self.color[u]], self.color[u]
        stack = sorted(self.out, key=key, reverse=True)
        visited = set()
        while stack:
            u = stack.pop()
            if u in visited:
                continue
            visited.add(u)
            yield u
            for adj in (self.inc, self.out):
                stack.extend(sorted(adj[u] - visited, key=key, reverse=True))


def describe(hub, order, edges) -> dict:
    """Return panel metadata. The short fingerprint is a filter, not a proof."""
    g = _Graph(hub, edges, order)
    return dict(hub=hub, nodes=len(g.out), arrows=len(g.edges), edges=g.edges,
                outer=len(g.out) - 1, feedback=g.feedback,
                forks=[u for u in g.out if len(g.out[u]) > 1],
                joins=[u for u in g.inc if len(g.inc[u]) > 1],
                on_cycle=g.on_cycle,
                fingerprint=sha256(repr(g.profile).encode()).hexdigest()[:16])


def same_shape(info1, info2) -> bool:
    """Check exact directed isomorphism fixing the hub, ignoring labels and style."""
    a, b = (_Graph(info['hub'], info['edges']) for info in (info1, info2))
    # Optional isolated outer nodes contribute only their count. Cached labels
    # (including the keys of on_cycle) must not constrain a renaming.
    if len(info1.get('on_cycle', a.out)) != len(info2.get('on_cycle', b.out)):
        return False
    if a.profile != b.profile:
        return False

    # Color refinement alone cannot distinguish some regular graphs. Build a
    # bijection and check every directed edge. Equal edge counts rule out extras.
    order = list(a.traversal())
    preferred = list(b.traversal())
    classes = defaultdict(list)
    for v in preferred:
        classes[b.color[v]].append(v)
    mapping, used = {}, set()

    def candidates(i):
        u = order[i]
        parents = [mapping[x] for x in a.inc[u] if x in mapping]
        children = [mapping[x] for x in a.out[u] if x in mapping]
        def valid(v):
            return (v not in used and b.color[v] == a.color[u]
                    and all(x in b.inc[v] for x in parents)
                    and all(x in b.out[v] for x in children))
        # This first guess handles interchangeable leaves without enumerating
        # pairings. On a cycle the next vertex is forced by the previous edge.
        first = preferred[i]
        if valid(first):
            yield first
        choices = [classes[a.color[u]]]
        choices.extend(b.out[x] for x in parents)
        choices.extend(b.inc[x] for x in children)
        for v in min(choices, key=len):
            if v != first and valid(v):
                yield v

    search = [candidates(0)]
    while search:
        i = len(mapping)
        for v in search[-1]:
            mapping[order[i]] = v
            used.add(v)
            if len(mapping) == len(order):
                return True
            search.append(candidates(i + 1))
            break
        else:
            search.pop()
            if mapping:
                used.remove(mapping.pop(order[i - 1]))
    return False
