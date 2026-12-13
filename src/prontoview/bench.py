"""Measure the design's budgets on a source: open time, navigation and search times, and server memory.

Budgets are measured, never predicted. Run on the benchmark ontologies in continuous integration; a result over its
budget fails the run. The budgets are stated for 10 million statements, so a run on a smaller source reports its size
beside each figure and is held to the same limits.
"""
from __future__ import annotations

import json
import random
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

import pyoxigraph as ox

from . import conform, contract, index as index_module, items, views

BUDGETS = {'open_seconds': 2.0, 'navigation_p95_ms': 100.0, 'search_p95_ms': 200.0, 'build_seconds': 600.0, 'memory_mb': 2048.0,
           # An item's form and its check before a change is sent (spec 002 I-09): held to the navigation and search budgets.
           'form_p95_ms': 100.0, 'item_check_p95_ms': 200.0}


def _p95(samples: list[float]) -> float:
    ordered = sorted(samples)
    return round(ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))], 2)


def measure(source: Path, cache: Path | None = None, samples: int = 200, seed: int = 7, vocabulary=None) -> dict:
    """`vocabulary` is a declaration whose roles and shapes are read with the source: by default the conformance kit's
    example, which the large fixture is written in."""
    vocabulary = vocabulary or contract.load().example
    shapes, roles = vocabulary.shapes_turtle(), vocabulary.roles
    files = index_module.source_files(source)
    folder = (Path(cache) if cache else Path.home() / '.cache/prontoview') / index_module.digest_of(files, (), roles)
    built = None
    if not (folder / 'ready.json').exists():
        started = time.perf_counter()
        index_module.open_source(source, cache, shapes, roles=roles).close()
        built = round(time.perf_counter() - started, 2)
    started = time.perf_counter()
    ix = index_module.open_source(source, cache, shapes, roles=roles)
    views.overview(ix)
    opened = round(time.perf_counter() - started, 3)
    rng = random.Random(seed)
    total = ix.db.execute('SELECT max(id) FROM terms').fetchone()[0]
    picks = []
    while len(picks) < samples:
        row = ix.db.execute('SELECT iri, label FROM terms WHERE id = ? AND out_degree > 0', (rng.randint(1, total),)).fetchone()
        if row:
            picks.append(row)
    hubs = [r[0] for r in ix.db.execute('SELECT iri FROM terms ORDER BY in_degree DESC LIMIT 5')]
    navigation = []
    for iri in [p[0] for p in picks] + hubs:
        for step in (lambda: views.focus(ix, iri), lambda: views.detail(ix, iri), lambda: views.children(ix, iri)):
            started = time.perf_counter()
            step()
            navigation.append((time.perf_counter() - started) * 1000)
    searches = []
    for _, label in picks:
        words = label.split()
        query = ' '.join(words[:2])[: max(3, len(' '.join(words[:2])) - 1)]
        started = time.perf_counter()
        views.search(ix, query)
        searches.append((time.perf_counter() - started) * 1000)
    # Building an item's form and checking an item, on the items that have rules first (spec 002 I-09).
    shape_store = ox.Store()
    for _, data in shapes:
        shape_store.load(data, ox.RdfFormat.TURTLE)
    typed = [r[0] for r in ix.db.execute("SELECT iri FROM terms WHERE layer = 'data' AND out_degree > 0 ORDER BY rank LIMIT ?", (samples * 5,))]
    typed = typed or [p[0] for p in picks]
    ix._rules = None  # the navigation above read the rules without the declared shapes; read them again with them
    rules = conform.rules_for(ix, shape_store)
    with_rules = [i for i in typed if any(rules.by_class.get(c) for c in rules.above(rules.types(ox.NamedNode(i))))]
    chosen = (with_rules + [i for i in typed if i not in set(with_rules)])[:samples]
    forms, checks, fields = [], [], 0
    for iri in chosen:
        started = time.perf_counter()
        fields += len(items.form(ix, shape_store, iri)['fields'])
        forms.append((time.perf_counter() - started) * 1000)
        started = time.perf_counter()
        items.check(ix, shape_store, iri, [], [])
        checks.append((time.perf_counter() - started) * 1000)
    result = {'source': [str(p) for p in files], 'triples': ix.info['triples'], 'terms': ix.info['terms'],
              'form_p95_ms': _p95(forms) if forms else None, 'item_check_p95_ms': _p95(checks) if checks else None,
              'items_measured': len(chosen), 'items_with_rules': len(with_rules[:samples]), 'form_fields': fields,
              'build_seconds': built if built is not None else json.loads((folder / 'ready.json').read_text()).get('build_seconds'),
              'open_seconds': opened, 'navigation_p95_ms': _p95(navigation), 'navigation_median_ms': round(statistics.median(navigation), 2),
              'search_p95_ms': _p95(searches), 'search_median_ms': round(statistics.median(searches), 2),
              'steps': len(navigation), 'searches': len(searches)}
    return result


def serving_memory(source: Path, cache: Path | None = None) -> float:
    """Peak resident memory, in MB, of a fresh process that opens an indexed source and runs the navigation workload."""
    code = ('import json,resource,sys; from pathlib import Path; from prontoview.bench import measure; '
            'measure(Path(sys.argv[1]), Path(sys.argv[2]) if sys.argv[2] else None, 100); '
            'print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)')
    run = subprocess.run([sys.executable, '-c', code, str(source), str(cache or '')], capture_output=True, text=True, check=True)
    kilobytes = int(run.stdout.strip().splitlines()[-1])
    return round(kilobytes / 1024 / (1024 if sys.platform == 'darwin' else 1), 1)


def report(source: Path, cache: Path | None = None, vocabulary=None) -> dict:
    result = measure(source, cache, vocabulary=vocabulary)
    result['memory_mb'] = serving_memory(source, cache)
    result['over_budget'] = {key: {'measured': result[key], 'budget': limit} for key, limit in BUDGETS.items()
                             if result.get(key) is not None and result[key] > limit}
    result['budgets'] = BUDGETS
    return result
