"""Create the page for one property (object or datatype).

Content, per the profile (datatype properties are treated the same as object
properties):
  * annotations           — every annotation triple (label, comment, ...)
  * domain / range        — rdfs:domain, rdfs:range
  * domain/rangeIncludes  — schema:domainIncludes, schema:rangeIncludes
  * axiomatic expressions — rdfs:subPropertyOf, owl:equivalentProperty,
                            owl:inverseOf, owl:TransitiveProperty / FunctionalProperty
  * a relations diagram   — Mermaid domain + range + subPropertyOf chain; any part
                            the graph does not declare is omitted
"""
from __future__ import annotations

from rdflib import RDF

from simple_ontology_generator import mermaid, rdflib_helpers as H
from simple_ontology_generator import page_helpers as PH
from simple_ontology_generator.rdflib_helpers import OWL, RDFS

KIND = {
    "object-property": PH.MODULE["object-property"],
    "datatype-property": PH.MODULE["datatype-property"],
}


def _term(o, graph) -> str:
    """Link to a domain/range value: a page xref for known terms, else an IRI link."""
    mod = PH.module_for(o, graph)
    if mod is not None:
        return PH.xref(o, graph)
    return H.link(o)


def _render(items, graph) -> str:
    if not items:
        return "—"
    return " +\n".join(_term(o, graph) for o in items)


def _domain_range_rows(graph, p) -> list[tuple[str, str]]:
    rows = []
    if H.domain(graph, p):
        rows.append(("Domain (rdfs:domain)", _render(H.domain(graph, p), graph)))
    if H.range(graph, p):
        rows.append(("Range (rdfs:range)", _render(H.range(graph, p), graph)))
    if H.domain_includes(graph, p):
        rows.append(("Domain includes (schema:domainIncludes)",
                     _render(H.domain_includes(graph, p), graph)))
    if H.range_includes(graph, p):
        rows.append(("Range includes (schema:rangeIncludes)",
                     _render(H.range_includes(graph, p), graph)))
    if not rows:
        rows.append(("Domain / range", "_Not declared._"))
    return rows


def _axiom_lines(graph, p) -> list[str]:
    lines: list[str] = []

    sub = H.subproperty_of(graph, p)
    if sub:
        lines += ["== Subproperty of (rdfs:subPropertyOf)", ""]
        lines += [f"* {PH.xref(s, graph)}" for s in sub] + [""]

    eq = H.equivalent(graph, p, OWL.equivalentProperty)
    if eq:
        lines += ["== Equivalent property (owl:equivalentProperty)", ""]
        lines += [f"* {PH.xref(e, graph)}" for e in eq] + [""]

    inv = H.equivalent(graph, p, OWL.inverseOf)
    if inv:
        lines += ["== Inverse of (owl:inverseOf)", ""]
        lines += [f"* {PH.xref(i, graph)}" for i in inv] + [""]

    types = {t for t in graph.objects(p, RDF.type)}
    if OWL.TransitiveProperty in types:
        lines += ["== Transitive (owl:TransitiveProperty)", ""]
        lines += ["This property is transitive.", ""]
    if OWL.FunctionalProperty in types:
        lines += ["== Functional (owl:FunctionalProperty)", ""]
        lines += ["This property is functional (at most one value per domain instance).", ""]

    if not lines:
        lines += ["_No axiomatic expressions are declared for this property._", ""]
    return lines


def create_property_page(prop, graph, kind: str = "object-property") -> None:
    label = H.first_label(graph, prop)
    comment = graph.value(prop, RDFS.comment)
    module = KIND[kind]

    out: list[str] = []
    out.append(f"= {label}")
    out.append("")
    if comment is not None:
        out.append(str(comment))
        out.append("")

    out.append("== Overview")
    out.append("")
    out.extend(PH.table([("IRI", H.link(prop))] + PH.annotation_rows(graph, prop)))

    out.append("== Domain / range")
    out.append("")
    out.extend(PH.table(_domain_range_rows(graph, prop)))

    out.append("== Axiomatic expressions")
    out.append("")
    out += _axiom_lines(graph, prop)

    diagram = mermaid.property_diagram(graph, prop)
    if diagram:
        out.append("== Relations")
        out.append("")
        out.append("Domain, range and the subPropertyOf chain — any relation the "
                   "ontology does not declare is omitted.")
        out.append("")
        out.append(diagram)

    PH.write_page("\n".join(out), prop, module, graph)
