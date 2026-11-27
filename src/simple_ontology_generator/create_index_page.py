"""Create the ontology landing (index) page.

Shows the ontology's title + description, a link to the machine-readable
`.ttl` attachment, and a grouped list of every term (classes, object
properties, datatype properties) as cross-page xrefs.
"""
from __future__ import annotations

from rdflib import RDF

from simple_ontology_generator import rdflib_helpers as H
from simple_ontology_generator import page_helpers as PH
from simple_ontology_generator.rdflib_helpers import OWL, DCTERMS


def _ontology_node(graph):
    for s in graph.subjects(RDF.type, OWL.Ontology):
        return s
    return None


def _title(graph, ont) -> str:
    if ont is not None:
        for pred in (DCTERMS.title, H.RDFS.label):
            v = graph.value(ont, pred)
            if v is not None:
                return str(v)
        return str(ont)
    return "Ontology"


def _description(graph, ont) -> str | None:
    if ont is not None:
        for pred in (DCTERMS.description, H.RDFS.comment):
            v = graph.value(ont, pred)
            if v is not None:
                return str(v)
    return None


def create_index_page(graph, classes, object_properties, datatype_properties,
                      page_name: str = "index") -> None:
    ont = _ontology_node(graph)

    out: list[str] = []
    out.append(f"= {_title(graph, ont)}")
    out.append("")
    desc = _description(graph, ont)
    if desc:
        out.append(desc)
        out.append("")

    out.append("Every page in this site is generated from the ontology graph. "
               "A machine-readable copy is attached here: ")
    out.append("xref:attachment$ontology.ttl[ontology.ttl]")
    out.append("")

    def section(title: str, terms):
        lines = [f"== {title} ({len(terms)})", ""]
        if not terms:
            lines += ["_None declared._", ""]
            return lines
        lines += [f"* {PH.xref(t, graph)}" for t in terms]
        lines.append("")
        return lines

    out += section("Classes", sorted(classes, key=lambda t: H.first_label(graph, t)))
    out += section("Object properties",
                   sorted(object_properties, key=lambda t: H.first_label(graph, t)))
    out += section("Datatype properties",
                   sorted(datatype_properties, key=lambda t: H.first_label(graph, t)))

    out_dir = "modules/ontology/pages"
    import os
    os.makedirs(out_dir, exist_ok=True)
    from pathlib import Path
    Path(os.path.join(out_dir, f"{page_name}.adoc")).write_text("\n".join(out), encoding="utf-8")
