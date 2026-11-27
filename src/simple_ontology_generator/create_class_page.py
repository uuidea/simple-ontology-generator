"""Create the page for one OWL class.

Content, per the profile:
  * annotations            — every annotation triple (label, comment, provenance, ...)
  * axiomatic expressions  — rdfs:subClassOf, owl:equivalentClass, restrictions,
                            owl:unionOf, owl:disjointWith
  * properties             — object/datatype properties whose schema:domainIncludes
                            contains this class OR one of its superclasses
  * a taxonomy diagram     — Mermaid super-/sub-class flowchart
"""
from __future__ import annotations

from rdflib import URIRef

from simple_ontology_generator import mermaid, rdflib_helpers as H
from simple_ontology_generator import page_helpers as PH
from simple_ontology_generator.rdflib_helpers import OWL, RDFS


def _axiom_rows(graph, cls) -> list[str]:
    lines: list[str] = []

    # rdfs:subClassOf (named superclasses)
    supers = H.named_superclasses(graph, cls)
    if supers:
        lines.append("== Superclass (rdfs:subClassOf)")
        lines.append("")
        for u in supers:
            lines.append(f"* {PH.xref(u, graph)}")
        lines.append("")

    # owl:equivalentClass
    eq = H.equivalent(graph, cls, OWL.equivalentClass)
    if eq:
        lines.append("== Equivalent class (owl:equivalentClass)")
        lines.append("")
        for e in eq:
            lines.append(f"* {PH.xref(e, graph)}")
        lines.append("")

    # owl:unionOf
    members = H.union_members(graph, cls)
    if members:
        lines.append("== Union of (owl:unionOf)")
        lines.append("")
        for m in members:
            lines.append(f"* {PH.xref(m, graph)}")
        lines.append("")

    # owl:Restriction axioms (anonymous)
    restr = H.restrictions_of(graph, cls)
    if restr:
        lines.append("== Restrictions (owl:Restriction)")
        lines.append("")
        lines.append("[cols=\"45%,55%\",options=\"header\"]")
        lines.append("|===")
        lines.append("| Property (owl:onProperty) | Restriction")
        lines.append("")
        for r in restr:
            op = H.curie(r["on_property"]) if r["on_property"] is not None else "—"
            facet = r["facet_label"] or ""
            val = r["facet_value"]
            if val is not None:
                if isinstance(val, URIRef):
                    val_txt = PH.xref(val, graph) if PH.module_for(val, graph) else H.link(val)
                else:
                    val_txt = H.esc(str(val))
                restriction = f"{facet} {val_txt}"
            else:
                restriction = facet or "—"
            lines.append(f"| {H.esc(op)}")
            lines.append(f"| {restriction}")
            lines.append("")
        lines.append("|===")
        lines.append("")

    # owl:disjointWith
    disj = H.equivalent(graph, cls, OWL.disjointWith)
    if disj:
        lines.append("== Disjoint with (owl:disjointWith)")
        lines.append("")
        for d in disj:
            lines.append(f"* {PH.xref(d, graph)}")
        lines.append("")

    if not lines:
        lines += ["_No axiomatic expressions are declared for this class._", ""]
    return lines


def _domain_properties_section(graph, cls) -> list[str]:
    lines = ["== Properties", ""]
    lines.append("Object and datatype properties whose `schema:domainIncludes` "
                 "contains this class, or one of its superclasses.")
    lines.append("")
    matches = H.properties_with_domain_includes(graph, cls)
    if not matches:
        lines += ["_No property declares this class (or a superclass) in its "
                  "`schema:domainIncludes`._", ""]
        return lines
    for p, matched in matches:
        suffix = "" if H.local(matched) == H.local(cls) else f" — via {H.curie(matched)}"
        lines.append(f"* {PH.xref(p, graph)}{suffix}")
    lines.append("")
    return lines


def create_class_page(cls, graph) -> None:
    label = H.first_label(graph, cls)
    comment = graph.value(cls, RDFS.comment)

    out: list[str] = []
    out.append(f"= {label}")
    out.append("")
    if comment is not None:
        out.append(str(comment))
        out.append("")

    out.append("== Overview")
    out.append("")
    out.extend(PH.table([("IRI", H.link(cls))] + PH.annotation_rows(graph, cls)))

    out += _axiom_rows(graph, cls)
    out += _domain_properties_section(graph, cls)

    diagram = mermaid.class_taxonomy(graph, cls)
    if diagram:
        out.append("== Taxonomy")
        out.append("")
        out.append("Super- and sub-class relations (rdfs:subClassOf).")
        out.append("")
        out.append(diagram)

    PH.write_page("\n".join(out), cls, PH.MODULE["class"], graph)
