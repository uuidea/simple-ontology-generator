"""Entry point: render an OWL ontology graph into Antora AsciiDoc modules.

Modules (written CWD-relative, like the data-catalog generator):
  modules/ontology/pages/index.adoc          the ontology landing page
  modules/ontology/attachments/ontology.ttl  the graph, serialized
  modules/ontology/nav.adoc                  the component navigation
  modules/class/pages/<id>.adoc              one page per owl:Class
  modules/object-property/pages/<id>.adoc    one page per owl:ObjectProperty
  modules/datatype-property/pages/<id>.adoc  one page per owl:DatatypeProperty
"""
from __future__ import annotations

import os
from pathlib import Path

from rdflib import RDF

from simple_ontology_generator import rdflib_helpers as H
from simple_ontology_generator import page_helpers as PH
from simple_ontology_generator.create_class_page import create_class_page
from simple_ontology_generator.create_index_page import create_index_page
from simple_ontology_generator.create_property_page import create_property_page
from simple_ontology_generator.rdflib_helpers import OWL

ROOTDIR = "modules"


def _clean(rootdir: str) -> None:
    if not os.path.isdir(rootdir):
        return
    for root, _dirs, files in os.walk(rootdir):
        for f in files:
            if f.endswith((".adoc", ".svg")):
                try:
                    os.remove(os.path.join(root, f))
                except OSError as exc:  # noqa: BLE001
                    print(f"  ! could not remove {os.path.join(root, f)}: {exc}")


def _collect(graph):
    classes = sorted({s for s in graph.subjects(RDF.type, OWL.Class)
                      if not any(t == OWL.Restriction for t in graph.objects(s, RDF.type))},
                     key=lambda s: H.first_label(graph, s))
    object_props = [s for s in graph.subjects(RDF.type, OWL.ObjectProperty)]
    datatype_props = [s for s in graph.subjects(RDF.type, OWL.DatatypeProperty)]
    # a node typed as both is a datatype property by OWL convention
    datatype_ids = {str(s) for s in datatype_props}
    object_props = [s for s in object_props if str(s) not in datatype_ids]
    return classes, object_props, datatype_props


def _nav(graph, classes, object_props, datatype_props) -> str:
    def block(header: str, terms, module: str) -> list[str]:
        lines = [f"** {header}"]
        for t in terms:
            lines.append(f"*** {PH.xref(t, graph)}")
        lines.append("")
        return lines

    lines = ["", f"* xref:ontology:index.adoc[]", ""]
    lines += block("Classes", classes, "class")
    lines += block("Object properties", object_props, "object-property")
    lines += block("Datatype properties", datatype_props, "datatype-property")
    return "\n".join(lines) + "\n"


def create_ontology(ontology_graph, rootdir: str = ROOTDIR, index_page_name: str = "index") -> int:
    _clean(rootdir)
    classes, object_props, datatype_props = _collect(ontology_graph)

    # ontology landing page
    create_index_page(ontology_graph, classes, object_props, datatype_props,
                      page_name=index_page_name)

    # machine-readable copy
    attach = f"{rootdir}/ontology/attachments"
    os.makedirs(attach, exist_ok=True)
    ontology_graph.serialize(destination=f"{attach}/ontology.ttl", format="turtle")

    # term pages
    for c in classes:
        create_class_page(c, ontology_graph)
    for p in object_props:
        create_property_page(p, ontology_graph, kind="object-property")
    for p in datatype_props:
        create_property_page(p, ontology_graph, kind="datatype-property")

    # nav
    nav_path = f"{rootdir}/ontology/nav.adoc"
    os.makedirs(os.path.dirname(nav_path), exist_ok=True)
    Path(nav_path).write_text(_nav(ontology_graph, classes, object_props, datatype_props),
                              encoding="utf-8")

    pages = [p for p in Path(rootdir).rglob("*.adoc")]
    print(f"  generated {len(pages)} AsciiDoc page(s) "
          f"({len(classes)} class, {len(object_props)} object property, "
          f"{len(datatype_props)} datatype property) under {rootdir}/")
    return 0
