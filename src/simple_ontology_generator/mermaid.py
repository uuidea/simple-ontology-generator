"""Mermaid diagrams (emitted as browser-side Antora Mermaid blocks).

Two diagram kinds, both a `graph TD` flowchart:

* class  — the class and its taxonomic relations: superclasses (above) and
           subclasses (below), edges labelled `subClassOf`.
* property — the property with its domain, range and the subPropertyOf chain.
           Any part the graph does not declare is simply omitted.
"""
from __future__ import annotations

import re

from simple_ontology_generator import rdflib_helpers as H


def _sanitize(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_]", "_", name)
    if not s or s[0].isdigit():
        s = "_" + s
    return s


class _IdMap:
    """Assign each IRI a unique, valid Mermaid node id."""

    def __init__(self) -> None:
        self._by_iri: dict[str, str] = {}
        self._taken: set[str] = set()

    def get(self, iri) -> str:
        key = str(iri)
        if key in self._by_iri:
            return self._by_iri[key]
        base = _sanitize(H.local(iri))
        nid, i = base, 1
        while nid in self._taken:
            nid, i = f"{base}_{i}", i + 1
        self._taken.add(nid)
        self._by_iri[key] = nid
        return nid


def _label(graph, iri) -> str:
    return str(H.first_label(graph, iri)).replace("\\", "\\\\").replace('"', '\\"')


def _node(imi: _IdMap, graph, iri) -> str:
    return f'{imi.get(iri)}["{_label(graph, iri)}"]'


def _block(name: str, lines: list[str]) -> str:
    body = "\n".join(lines)
    return f"[mermaid, {name}, svg]\n---- \n{body}\n\n----\n\n"


def class_taxonomy(graph, cls) -> str | None:
    """Taxonomic diagram for a class. None if it has no super/subclasses."""
    supers = H.named_superclasses(graph, cls)
    subs = H.subclasses(graph, cls)
    if not supers and not subs:
        return None
    imi = _IdMap()
    lines = ["graph TD", f"    {_node(imi, graph, cls)}"]
    for u in supers:
        lines.append(f"    {imi.get(cls)} -->|subClassOf| {_node(imi, graph, u)}")
    for v in subs:
        lines.append(f"    {_node(imi, graph, v)} -->|subClassOf| {imi.get(cls)}")
    return _block(f"{H.local(cls)}-taxonomy", lines)


def property_diagram(graph, prop) -> str | None:
    """Domain / range / subPropertyOf diagram for a property (omit if absent)."""
    doms = H.domain(graph, prop)
    rngs = H.range(graph, prop)
    chain = H.subproperty_ancestors(graph, prop)
    if not doms and not rngs and not chain:
        return None
    imi = _IdMap()
    lines = ["graph TD", f"    {_node(imi, graph, prop)}"]
    for d in doms:
        lines.append(f"    {imi.get(prop)} -->|domain| {_node(imi, graph, d)}")
    for r in rngs:
        lines.append(f"    {imi.get(prop)} -->|range| {_node(imi, graph, r)}")
    prev = imi.get(prop)
    for a in chain:
        aid = imi.get(a)
        lines.append(f"    {prev} -->|subPropertyOf| {_node(imi, graph, a)}")
        prev = aid
    return _block(f"{H.local(prop)}-relations", lines)
