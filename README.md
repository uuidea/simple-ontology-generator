# simple-ontology-generator

A small package that renders an **OWL ontology** (an `rdflib.Graph`) into a set
of cross-linked **Antora** AsciiDoc pages:

- one page per **class** (`owl:Class`),
- one page per **object property** (`owl:ObjectProperty`),
- one page per **datatype property** (`owl:DatatypeProperty`),
- an **ontology landing** page, a **navigation** file, and the ontology itself
  serialized to `modules/ontology/attachments/ontology.ttl`.

Content is read straight from the graph with rdflib, so what a page shows is
exactly what a validator checks. Diagrams are emitted as **browser-side Mermaid
** blocks (Antora Mermaid extension) — no image tooling at build time.

## Page content

**Class** — annotations; axiomatic expressions (`rdfs:subClassOf`,
`owl:equivalentClass`, `owl:Restriction`, `owl:unionOf`, `owl:disjointWith`);
object/datatype properties whose `schema:domainIncludes` contains the class
**or one of its superclasses**; and a Mermaid **taxonomy** diagram
(super-/sub-class relations).

**Object property / datatype property** — annotations; `rdfs:domain` /
`rdfs:range`; `schema:domainIncludes` / `schema:rangeIncludes`; axiomatic
expressions (`rdfs:subPropertyOf`, `owl:equivalentProperty`, `owl:inverseOf`,
`owl:TransitiveProperty`, `owl:FunctionalProperty`); and a Mermaid **relations**
diagram (domain, range, subPropertyOf chain) — **any relation the ontology does
not declare is omitted**.

## Usage

```python
from rdflib import Graph
from simple_ontology_generator import create_ontology

graph = Graph()
graph.parse("my-ontology.ttl", format="turtle")

# writes modules/... into the CWD (set CWD to the Antora component root):
create_ontology(graph)
```

Expected module layout (CWD-relative):

```
modules/ontology/pages/index.adoc
modules/ontology/attachments/ontology.ttl
modules/ontology/nav.adoc
modules/class/pages/<id>.adoc
modules/object-property/pages/<id>.adoc
modules/datatype-property/pages/<id>.adoc
```

## Notes

- Page identifiers come from `dcterms:identifier` when present, else the IRI's
  last path/fragment segment.
- A term must be *typed* for the generator to pick it up: `a owl:Class`,
  `a owl:ObjectProperty`, or `a owl:DatatypeProperty`. (A property the
  `owl:ObjectOrDatatypeProperty` umbrella is also matched when it additionally
  carries one of those two types.)

## License

GNU General Public License v3.0 (see [LICENSE](LICENSE)).
