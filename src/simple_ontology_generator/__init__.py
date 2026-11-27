"""simple_ontology_generator.

A small package that renders an OWL ontology (an rdflib Graph) into a set of
cross-linked Antora AsciiDoc pages: one page per class, one per object
property, one per datatype property, plus an ontology landing page and a nav.

Page content is read straight from the graph with rdflib, so what a page shows
is exactly what a validator checks. Diagnostics (Mermaid) are emitted as
browser-side Antora Mermaid blocks.
"""

__all__ = ["create_ontology"]
__version__ = "0.1.0"

from simple_ontology_generator.create_ontology import create_ontology  # noqa: F401
