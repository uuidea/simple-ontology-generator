"""rdflib query + AsciiDoc helpers for the ontology generator.

Everything reads the ontology as a plain rdflib Graph. Structural predicates
(subClassOf, domain, range, includes, unionOf, subPropertyOf, ...) are treated
as *axioms/structure* and rendered in dedicated sections; every other
predicate-valued triple on a term is treated as an *annotation* and rendered
in the annotation table. That keeps the generator generic over whatever
annotation vocabulary a conforming ontology uses.
"""
from __future__ import annotations

import re

from rdflib import BNode, Literal, Namespace, RDF, URIRef
from rdflib.namespace import RDFS, XSD

RDFS = RDFS
OWL = Namespace("http://www.w3.org/2002/07/owl#")
SCHEMA = Namespace("http://schema.org/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
VANN = Namespace("http://www.w3.org/2007/05/pervasive/vann#")
XSD = XSD

# Prefixes used to shorten IRIs in tables and node labels.
_KNOWN_PREFIXES = [
    ("http://www.w3.org/ns/dcat#", "dcat"),
    ("http://www.w3.org/ns/dqv#", "dqv"),
    ("http://www.w3.org/ns/odrl/2/", "odrl"),
    ("http://www.w3.org/ns/prov#", "prov"),
    ("http://purl.org/dc/terms/", "dcterms"),
    ("http://www.w3.org/2004/02/skos/core#", "skos"),
    ("http://xmlns.com/foaf/0.1/", "foaf"),
    ("http://www.w3.org/2001/XMLSchema#", "xsd"),
    ("http://www.w3.org/2002/07/owl#", "owl"),
    ("http://www.w3.org/2000/01/rdf-schema#", "rdfs"),
    ("http://www.w3.org/2006/vcard/ns#", "vann"),
    ("http://www.w3.org/2007/05/pervasive/vann#", "vann"),
    ("http://schema.org/", "schema"),
    ("https://energinet.dk/im-data-catalog/", "imdc"),
    ("https://energinet.dk/", "energinet"),
]

# Structural / axiomatic predicates — NOT rendered as "annotations".
STRUCTURAL = {
    RDF.type,
    RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range,
    RDFS.isDefinedBy,
    OWL.equivalentClass, OWL.equivalentProperty, OWL.unionOf, OWL.disjointWith,
    OWL.inverseOf, OWL.imports, OWL.restrictionOn,
    SCHEMA.domainIncludes, SCHEMA.rangeIncludes,
}

# Restriction facets (an owl:Restriction has exactly one of these).
_RESTRICTION_FACETS = (
    ("owl:someValuesFrom", OWL.someValuesFrom),
    ("owl:allValuesFrom", OWL.allValuesFrom),
    ("owl:hasValue", OWL.hasValue),
    ("owl:cardinality", OWL.cardinality),
    ("owl:minCardinality", OWL.minCardinality),
    ("owl:maxCardinality", OWL.maxCardinality),
)


# ---------------------------------------------------------------------------
# Small string helpers
# ---------------------------------------------------------------------------
def local(iri) -> str:
    """Last path/fragment segment of an IRI (a readable local name)."""
    s = str(iri)
    return s.rsplit("#", 1)[-1].rsplit("/", 1)[-1]


def curie(iri) -> str:
    """Shorten an IRI to `prefix:local` where a known prefix applies."""
    s = str(iri)
    for prefix, name in _KNOWN_PREFIXES:
        if s.startswith(prefix):
            return f"{name}:{s[len(prefix):]}"
    return s


def esc(text) -> str:
    """Escape a value for use inside an AsciiDoc table cell."""
    return str(text).replace("\\", "\\\\").replace("|", "\\|")


def value_text(obj) -> str:
    """Human text for a triple object (literal as-is; IRI as a link target)."""
    return str(obj)


def link(iri) -> str:
    return f"<{iri}>"


# ---------------------------------------------------------------------------
# Identifier (page name / mermaid node id source)
# ---------------------------------------------------------------------------
def get_id(resource, graph=None) -> str:
    """Page id: dcterms:identifier if present, else the IRI's local name."""
    if graph is not None:
        ident = graph.value(resource, DCTERMS.identifier)
        if ident is not None:
            return re.sub(r"[^A-Za-z0-9_-]", "-", str(ident))
    return local(resource)


def is_class(graph, s) -> bool:
    return (s, RDF.type, OWL.Class) in graph


def is_object_property(graph, s) -> bool:
    return (s, RDF.type, OWL.ObjectProperty) in graph


def is_datatype_property(graph, s) -> bool:
    return (s, RDF.type, OWL.DatatypeProperty) in graph


# ---------------------------------------------------------------------------
# Annotations
# ---------------------------------------------------------------------------
def annotations(graph, s) -> list[tuple[str, object]]:
    """All (predicate, object) annotation triples on `s` (structural ones out)."""
    out = []
    for p, o in graph.predicate_objects(s):
        if p in STRUCTURAL:
            continue
        if isinstance(o, BNode):
            continue
        out.append((p, o))
    out.sort(key=lambda po: (curie(po[0]), str(po[1])))
    return out


def first_label(graph, s) -> str:
    v = graph.value(s, RDFS.label)
    return str(v) if v is not None else local(s)


# ---------------------------------------------------------------------------
# Class structure / axioms
# ---------------------------------------------------------------------------
def _named(g, s, pred):
    return [o for o in g.objects(s, pred) if isinstance(o, URIRef)]


def named_superclasses(graph, s) -> list:
    """Direct rdfs:subClassOf named classes (restrictions excluded)."""
    return [o for o in graph.objects(s, RDFS.subClassOf) if isinstance(o, URIRef)]


def subclasses(graph, s) -> list:
    """Classes whose rdfs:subClassOf is `s` (a named class)."""
    out = []
    for sub in graph.subjects(RDFS.subClassOf, s):
        if isinstance(sub, URIRef) and any(t == OWL.Class for t in graph.objects(sub, RDF.type)):
            out.append(sub)
    return sorted(set(out), key=lambda x: first_label(graph, x))


def superclasses_closure(graph, s) -> list:
    """Transitive closure of named superclasses (for 'superclass in domainIncludes')."""
    seen: list = []
    frontier = [s]
    while frontier:
        nxt = frontier.pop()
        for sup in named_superclasses(graph, nxt):
            if sup not in seen:
                seen.append(sup)
                frontier.append(sup)
    return seen


def restrictions_of(graph, s) -> list[dict]:
    """The anonymous owl:Restriction nodes in `s`'s rdfs:subClassOf set."""
    out = []
    for o in graph.objects(s, RDFS.subClassOf):
        if isinstance(o, BNode) and (o, RDF.type, OWL.Restriction) in graph:
            on_property = graph.value(o, OWL.onProperty)
            facet_label = None
            facet_value = None
            for label, pred in _RESTRICTION_FACETS:
                if (o, pred, None) in graph:
                    facet_label = label
                    facet_value = graph.value(o, pred)
                    break
            out.append({
                "on_property": on_property,
                "facet_label": facet_label,
                "facet_value": facet_value,
            })
    return out


def union_members(graph, s) -> list:
    """Members of an owl:unionOf rdf:List (`( a b c )`)."""
    head = graph.value(s, OWL.unionOf)
    if head is None:
        return []
    members = []
    node = head
    while node is not None and node is not RDF.nil:
        first = graph.value(node, RDF.first)
        if first is None:
            break
        members.append(first)
        node = graph.value(node, RDF.rest)
    return members


def equivalent(graph, s, pred) -> list:
    return [o for o in graph.objects(s, pred) if isinstance(o, URIRef)]


# ---------------------------------------------------------------------------
# Property structure
# ---------------------------------------------------------------------------
def domain(graph, p) -> list:
    return _named(graph, p, RDFS.domain)


def range(graph, p) -> list:
    return _named(graph, p, RDFS.range)


def domain_includes(graph, p) -> list:
    return _named(graph, p, SCHEMA.domainIncludes)


def range_includes(graph, p) -> list:
    return _named(graph, p, SCHEMA.rangeIncludes)


def subproperty_of(graph, p) -> list:
    """Direct super-properties (rdfs:subPropertyOf)."""
    return _named(graph, p, RDFS.subPropertyOf)


def subproperty_ancestors(graph, p) -> list:
    """Transitive chain of super-properties, nearest first."""
    out: list = []
    frontier = [p]
    while frontier:
        cur = frontier.pop(0)
        for sup in subproperty_of(graph, cur):
            if sup not in out:
                out.append(sup)
                frontier.append(sup)
    return out


def properties_with_domain_includes(graph, cls) -> list[tuple[str, object]]:
    """Object/datatype properties whose schema:domainIncludes lists `cls` or any
    of its superclasses. Returns (property, the matched included class)."""
    matches: list[tuple] = []
    seen = set()
    candidates = {cls} | set(superclasses_closure(graph, cls))
    for p in graph.subjects(RDF.type, OWL.ObjectProperty):
        for inc in _named(graph, p, SCHEMA.domainIncludes):
            if inc in candidates and p not in seen:
                seen.add(p)
                matches.append((p, inc))
    for p in graph.subjects(RDF.type, OWL.DatatypeProperty):
        for inc in _named(graph, p, SCHEMA.domainIncludes):
            if inc in candidates and p not in seen:
                seen.add(p)
                matches.append((p, inc))
    matches.sort(key=lambda m: first_label(graph, m[0]))
    return matches
