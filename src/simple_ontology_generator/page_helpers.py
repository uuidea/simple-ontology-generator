"""Shared AsciiDoc + Antora page helpers (tables, links, nav, file output)."""
from __future__ import annotations

import os
from pathlib import Path

from rdflib import URIRef

from simple_ontology_generator import rdflib_helpers as H
from simple_ontology_generator.rdflib_helpers import (
    OWL, RDF, RDFS, SCHEMA, SKOS,
)

# Antora module name per term kind (a module = a `modules/<name>/` dir).
MODULE = {
    "class": "class",
    "object-property": "object-property",
    "datatype-property": "datatype-property",
}
INDEX_MODULE = "ontology"


def module_for(resource, graph) -> str | None:
    """The Antora module that renders a given resource (None if unknown)."""
    types = {t for t in graph.objects(resource, RDF.type)}
    if OWL.ObjectProperty in types:
        return MODULE["object-property"]
    if OWL.DatatypeProperty in types:
        return MODULE["datatype-property"]
    if OWL.Class in types:
        return MODULE["class"]
    if SKOS.Concept in types:
        return "concept"
    return None


def xref(resource, graph) -> str:
    """A cross-module xref to the page for `resource`, or a plain IRI link."""
    mod = module_for(resource, graph)
    label = H.first_label(graph, resource)
    if mod is None:
        return H.link(resource)
    return f"xref:{mod}:{H.get_id(resource, graph)}.adoc[{label}]"


def table(rows: list[tuple[str, str]]) -> list[str]:
    """A two-column AsciiDoc table from (label, value) rows."""
    out = ['[cols="35%,65%",options="header"]', "|===", "| Property | Value", ""]
    for label, value in rows:
        out.append(f"| {H.esc(label)}")
        out.append(f"| {value}")
        out.append("")
    out.append("|===")
    out.append("")
    return out


def annotation_rows(graph, s) -> list[tuple[str, str]]:
    """Every annotation triple on `s` as (name, value) rows (structural out)."""
    rows = []
    for p, o in H.annotations(graph, s):
        name = H.curie(p).rsplit(":", 1)[-1]
        if isinstance(o, URIRef):
            val = f"link:{o}[{H.esc(H.curie(o))}]"
        else:
            val = H.esc(str(o))
        rows.append((name, val))
    return rows


def annotation_table(graph, s) -> list[str]:
    """Render every annotation triple on `s` as a `predicate | value` table."""
    return table(annotation_rows(graph, s))


def write_page(adoc: str, resource, module: str, graph) -> Path:
    """Write `adoc` to modules/<module>/pages/<id>.adoc (CWD-relative)."""
    out_dir = f"modules/{module}/pages"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{H.get_id(resource, graph)}.adoc")
    Path(path).write_text(adoc, encoding="utf-8")
    return Path(path)


def nav_entry(resource, graph) -> str:
    return f"** {xref(resource, graph)}"
