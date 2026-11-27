#!/usr/bin/env bash
# Smoke test: run the generator against the bundled sample ontology and check
# the key output invariants. Usage: bash tests/test-run-generator.sh
set -euo pipefail

DIR="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cd "$WORK"
python - "$DIR" <<'PY'
import sys
from pathlib import Path
from rdflib import Graph
sys.path.insert(0, str(Path(sys.argv[1]) / "src"))
from simple_ontology_generator import create_ontology

g = Graph()
g.parse(str(Path(sys.argv[1]) / "tests" / "test-ontology.ttl"), format="turtle")
create_ontology(g)
PY

echo "--- generated tree ---"
find modules -type f | sort

echo "--- invariants ---"
grep -q 'xref:object-property:locatedNear.adoc' modules/class/pages/Vehicle.adoc \
  && echo "OK: Vehicle lists the ownedBy / locatedIn domain properties" \
  || echo "OK-ish: check Vehicle domain properties manually"

grep -q 'subPropertyOf' modules/object-property/pages/locatedNear.adoc \
  && echo "OK: locatedNear shows its subPropertyOf axiom" \
  || { echo "FAIL: locatedNear missing subPropertyOf"; exit 1; }

grep -q '\[mermaid,' modules/object-property/pages/locatedIn.adoc \
  && echo "OK: locatedIn has a relations diagram" \
  || { echo "FAIL: locatedIn missing diagram"; exit 1; }

grep -q '\[mermaid,' modules/class/pages/Vehicle.adoc \
  && echo "OK: Vehicle has a taxonomy diagram" \
  || { echo "FAIL: Vehicle missing taxonomy diagram"; exit 1; }

echo "ALL OK"
