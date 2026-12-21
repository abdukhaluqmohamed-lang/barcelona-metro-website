"""Reproduce the BIC10103 Barcelona Metro academic graph analysis.
Python 3.10+; standard library only. Run: python barcelona_metro_analysis.py
Topology follows the official TMB map. Times and distances are assumptions
retained from the supplied draft, NOT measured or official timetable data.
Fare scenario: EUR 2.90 per uninterrupted metro journey (2026 single ticket).
"""
from collections import Counter
from heapq import heappop, heappush
from itertools import combinations
from math import inf, isclose
from pathlib import Path
import json

STATIONS = {
    1: 'Espanya', 2: 'Sants Estacio', 3: 'Universitat', 4: 'Catalunya',
    5: 'Passeig de Gracia', 6: 'Urquinaona', 7: 'Diagonal', 8: 'Verdaguer',
    9: 'Sagrada Familia', 10: 'Tetuan', 11: 'Jaume I', 12: 'Arc de Triomf',
}
# u, v, metro line, assumed minutes, assumed kilometres
EDGES = [
    (1, 2, 'L3', 3, 1.1), (1, 3, 'L1', 4, 1.6),
    (1, 4, 'L3', 6, 2.5), (2, 7, 'L5', 5, 2.2),
    (3, 4, 'L1', 2, 0.6), (3, 5, 'L2', 2, 0.8),
    (4, 5, 'L3', 2, 0.6), (4, 6, 'L1', 2, 0.5),
    (5, 6, 'L4', 2, 0.6), (5, 7, 'L3', 2, 0.7),
    (5, 8, 'L4', 3, 1.1), (5, 10, 'L2', 2, 0.7),
    (6, 11, 'L4', 2, 0.7), (6, 12, 'L1', 2, 0.7),
    (7, 8, 'L5', 2, 0.8), (8, 9, 'L5', 2, 0.8),
    (9, 10, 'L2', 3, 1.2),
]
EPS = 1e-9
FARE_EUR = 2.90


def graph(excluded=(), metric='time', removed_edge=None):
    """Adjacency dictionary; every retained vertex exists, even if isolated."""
    if metric not in ('time', 'distance'):
        raise ValueError('Unknown weight metric')
    weight_index = 3 if metric == 'time' else 4
    g = {v: {} for v in STATIONS if v not in excluded}
    for edge in EDGES:
        u, v = edge[:2]
        if u not in g or v not in g:
             continue
        if removed_edge and {u, v} == set(removed_edge):
             continue
        g[u][v] = g[v][u] = edge[weight_index]
    return g


def dijkstra(g, source, target=None):
    """Return distances, ALL equal-cost predecessors and settlement trace.
    Target mode stops when the target is popped and settled, not discovered.
    All weights must be positive here so predecessor paths are acyclic.
    """
    if source not in g or (target is not None and target not in g):
        raise ValueError('Source/target is absent')
    if any(w <= 0 for row in g.values() for w in row.values()):
        raise ValueError('This implementation requires positive weights')
    distances = dict.fromkeys(g, inf)
    predecessors = {v: [] for v in g}
    distances[source] = 0
    heap = [(0, source)]
    settled, trace = set(), []
    while heap:
        value, u = heappop(heap)
        if u in settled or value > distances[u] + EPS:
            continue
        settled.add(u)
        improvements = []
        for v, weight in sorted(g[u].items()):
            candidate = value + weight
            if candidate < distances[v] - EPS:





                distances[v], predecessors[v] = candidate, [u]
                heappush(heap, (candidate, v))
                improvements.append(f'S{v}={candidate:g}')
            elif isclose(candidate, distances[v], abs_tol=EPS, rel_tol=0):
                if u not in predecessors[v]:
                    predecessors[v].append(u)
        trace.append({'node': u, 'distance': value,
                      'improvements': improvements})
        if u == target:
            break
    return distances, predecessors, trace


def all_shortest_paths(g, source, target):
    distances, predecessors, _ = dijkstra(g, source, target)
    if distances[target] == inf:
        return inf, []
    def reconstruct(v):
        if v == source:
            return [[source]]
        return [p + [v] for u in sorted(predecessors[v])
                for p in reconstruct(u)]
    return distances[target], reconstruct(target)


def components(g):
    seen, groups = set(), []
    for start in g:
        if start in seen:
            continue
        pending, group = [start], []
        seen.add(start)
        while pending:
            u = pending.pop()
            group.append(u)
            for v in g[u]:
                if v not in seen:
                     seen.add(v)
                     pending.append(v)
        groups.append(sorted(group))
    return groups


def route_details(path):
    lookup = {frozenset((u, v)): (line, minutes, km)
              for u, v, line, minutes, km in EDGES}
    used = [lookup[frozenset((u, v))] for u, v in zip(path, path[1:])]
    lines = [item[0] for item in used]
    return {'path': path, 'minutes': sum(x[1] for x in used),
            'km': round(sum(x[2] for x in used), 2), 'lines': lines,
            'transfers': sum(a != b for a, b in zip(lines, lines[1:])),
            'fare_eur': FARE_EUR if used else 0.0}


def floyd_warshall(g):
    """Independent all-pairs oracle used only for validation."""
    result = {u: {v: 0 if u == v else g[u].get(v, inf) for v in g}
              for u in g}
    for k in g:
        for u in g:
            for v in g:
                result[u][v] = min(result[u][v], result[u][k] + result[k][v])
    return result


def analyse():
    g, without5 = graph(), graph(excluded=(5,))
    degrees = {v: len(g[v]) for v in g}
    base = {s: dijkstra(g, s)[0] for s in g}
    after = {s: dijkstra(without5, s)[0] for s in without5}
    cases = []
    for s, t in [(2, 9), (1, 12), (2, 11)]:
        best, paths = all_shortest_paths(g, s, t)
        km, distance_paths = all_shortest_paths(graph(metric='distance'), s, t)
        cases.append({'source': s, 'target': t, 'best_minutes': best,
                      'routes': [route_details(p) for p in paths],
                      'best_km': round(km, 2), 'distance_paths': distance_paths})
    changes = []
    for s, t in combinations(without5, 2):





        changes.append({'source': s, 'target': t, 'before': base[s][t],
                        'after': after[s][t],
                        'increase_percent': round(100 *
                            (after[s][t] / base[s][t] - 1), 4)})
    return {'vertices': len(g), 'edges': len(EDGES), 'degrees': degrees,
            'density': 2 * len(EDGES) / (len(g) * (len(g) - 1)),
            'components': components(g), 'cases': cases,
            'articulation_points': [v for v in g
                if len(components(graph(excluded=(v,)))) > 1],
            'bridges': [[u, v] for u, v, *_ in EDGES
                if len(components(graph(removed_edge=(u, v)))) > 1],
            'without_S5_components': components(without5),
            'without_S6_components': components(graph(excluded=(6,))),
            'S5_removal_changes': changes,
            'largest_S5_increase': max(changes,
                key=lambda row: row['increase_percent']),
            'case1_trace': dijkstra(g, 2, 9)[2]}


def validate(result):
    """Assertions check implementation/model consistency, not empirical data."""
    checks = []
    def check(name, condition):
         if not condition:
             raise AssertionError(name)
         checks.append(name)
    g = graph()
    check('12 vertices; 17 unique undirected edges',
           len(g) == 12 and len(EDGES) ==
           len({frozenset(e[:2]) for e in EDGES}) == 17)
    check('Symmetry and strictly positive weights', all(
           g[v].get(u) == w and w > 0 for u in g for v, w in g[u].items()))
    expected = {1:3, 2:2, 3:3, 4:4, 5:6, 6:4,
                 7:3, 8:3, 9:2, 10:2, 11:1, 12:1}
    check('All degrees; handshaking lemma; density',
           result['degrees'] == expected and sum(expected.values()) == 34
           and isclose(result['density'], 34/132))
    check('Connected baseline; unique cut vertex S6',
           len(result['components']) == 1 and result['articulation_points'] == [6])
    check('Exactly two bridges', result['bridges'] == [[6,11], [6,12]])
    check('Case 1: unique 9-minute path',
           all_shortest_paths(g, 2, 9) == (9, [[2,7,8,9]]))
    check('Case 2: all three 10-minute paths',
           set(map(tuple, all_shortest_paths(g, 1, 12)[1])) ==
           {(1,3,4,6,12), (1,4,6,12), (1,3,5,6,12)}
           and all_shortest_paths(g, 1, 12)[0] == 10)
    check('Case 3: unique 11-minute path; two transfers',
           all_shortest_paths(g, 2, 11) == (11, [[2,7,5,6,11]])
           and route_details([2,7,5,6,11])['transfers'] == 2)
    check('S5 removal remains connected; S6 removal has three components',
           len(result['without_S5_components']) == 1 and
           result['without_S6_components'] ==
           [[1,2,3,4,5,7,8,9,10], [11], [12]])
    changes = {(x['source'], x['target']): x
                for x in result['S5_removal_changes']}
    check('Closure examples: 75%, 18.1818%, maximum 475%',
           changes[7,10]['after'] == 7 and
           changes[2,11]['after'] == 13 and
           result['largest_S5_increase']['increase_percent'] == 475.0)
    for metric in ['time', 'distance']:
        gg = graph(metric=metric)
        oracle = floyd_warshall(gg)
        check(f'Dijkstra equals Floyd-Warshall for all 144 {metric} pairs',
               all(isclose(dijkstra(gg, s)[0][t], oracle[s][t], abs_tol=EPS)
                   for s in gg for t in gg))
    check('Self path and unreachable path',
           all_shortest_paths(g, 1, 1) == (0, [[1]]) and
           all_shortest_paths(graph(excluded=(6,)), 1, 11) == (inf, []))
    bad = {1:{2:-1}, 2:{1:-1}}
    try:
        dijkstra(bad, 1)
    except ValueError:
        rejected = True
    else:
        rejected = False
    check('Negative weights rejected', rejected)
    check('Fare charged once per non-empty journey; not per edge',
           all(row['fare_eur'] == 2.90 for c in result['cases']
               for row in c['routes']) and route_details([1])['fare_eur'] == 0)





    return checks


if __name__ == '__main__':
    output = analyse()
    checks = validate(output)
    output['validation'] = {'passed': len(checks), 'checks': checks}
    dest = Path(__file__).with_name('analysis_results.json')
    dest.write_text(json.dumps(output, indent=2), encoding='utf-8')
    print('BARCELONA METRO ACADEMIC MODEL - EXECUTED RESULTS')
    print('Weights: assumed minutes/km; not verified passenger journey times.')
    print(f"Vertices={output['vertices']} Edges={output['edges']} "
          f"Density={output['density']:.6f} Degree sum="
          f"{sum(output['degrees'].values())}")
    for case in output['cases']:
        for row in case['routes']:
            path = ' -> '.join(f'S{v}' for v in row['path'])
            print(f"{path}: {row['minutes']} min; {row['km']:.1f} km; "
                  f"{row['transfers']} transfers; EUR {row['fare_eur']:.2f}")
    print('Cut vertices:', output['articulation_points'])
    print('Bridges:', output['bridges'])
    print('Maximum S5-removal increase:', output['largest_S5_increase'])
    print(f'VALIDATION: {len(checks)} checks passed; 0 failed.')
    print('Saved:', dest.name)
