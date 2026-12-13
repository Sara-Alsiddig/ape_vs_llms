import hashlib
import json
import sys
from pathlib import Path
from collections import defaultdict

from rdflib import RDFS, Graph, URIRef

REPO_ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY_PATH = REPO_ROOT / "ape/APE_UseCases/MassSpectometry/edam.owl"
TOOL_ANNOTATIONS_PATH = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else REPO_ROOT / "ape/APE_UseCases/MassSpectometry/bio.tools_fragment.json"
OUTPUT_PATH = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parent / "domain_ref.json"

with open(TOOL_ANNOTATIONS_PATH) as f:
    tool_annotations = json.load(f)
g = Graph()
g.parse(str(ONTOLOGY_PATH))

# Skip blank-node objects: rdfs:subClassOf can point at anonymous
# property restrictions, not just real parent classes.
edges = [
    (child, parent)
    for child, parent in g.subject_objects(RDFS.subClassOf)
    if isinstance(child, URIRef) and isinstance(parent, URIRef)
]

children_of = defaultdict(list)
for child, parent in edges:
    children_of[parent].append(child)
    
parents_of = defaultdict(list)
for child, parent in edges:
    parents_of[child].append(parent)

def closure(root):
    # BFS over subClassOf edges. Deprecated terms are excluded
    # automatically: EDAM reparents them under owl:DeprecatedClass,
    # so they're unreachable from a real taxonomy root.
    visited = {root}
    frontier = [root]
    while frontier:
        node = frontier.pop()
        for child in children_of[node]:
            if child not in visited:
                visited.add(child)
                frontier.append(child)
    return visited

def ancestors(term):
    # BFS upward over subClassOf edges -- the full chain of broader terms
    # a term is a specific case of, not just its immediate parent.
    visited = {term}
    frontier = [term]
    result = []
    while frontier:
        node = frontier.pop()
        for parent in parents_of[node]:
            if parent not in visited:
                visited.add(parent)
                result.append(parent)
                frontier.append(parent)
    return result

data_terms = closure(URIRef("http://edamontology.org/data_0006"))

assert URIRef("http://edamontology.org/data_0943") in data_terms  # No1 input
assert URIRef("http://edamontology.org/data_2016") in data_terms  # No1 output
assert URIRef("http://edamontology.org/data_0835") not in data_terms  # deprecated, must be excluded

format_terms = closure(URIRef("http://edamontology.org/format_1915"))
operation_terms = closure(URIRef("http://edamontology.org/operation_0004"))

def short_id(uri):
    # EDAM term URIs are always "http://edamontology.org/<id>";
    # keep just the <id> part for readability.
    return str(uri).rsplit("/", 1)[-1]

data_ids = sorted(short_id(t) for t in data_terms)
format_ids = sorted(short_id(t) for t in format_terms)
operation_ids = sorted(short_id(t) for t in operation_terms)

# Human-readable labels for EDAM terms, needed for a readable tool catalog.
# Looked up over every term in the ontology, not just data_terms |
# format_terms | operation_terms: a term can be deprecated (correctly
# excluded from those domain-validity sets by closure()) while still
# needing a label -- e.g. a tool annotation can reference a now-deprecated
# term. IDs are unique across data/format/operation, so one merged dict is safe.
term_labels = {}
for term, label in g.subject_objects(RDFS.label):
    if isinstance(term, URIRef) and str(term).startswith("http://edamontology.org/"):
        term_labels[short_id(term)] = str(label)
def term_obj(uri):
    short = short_id(uri)
    return {"id": short, "label": term_labels.get(short)}

def operation_obj(uri):
    # Operations also carry their full subClassOf ancestry, so a tool
    # annotated with a specific operation (e.g. PTM localization) is
    # visibly an instance of the broader terms a constraint may name
    # (e.g. PTM identification) -- the same raw edam.owl facts APE reads.
    obj = term_obj(uri)
    obj["ancestors"] = [term_obj(a) for a in ancestors(URIRef(uri)) if a in operation_terms]
    return obj

def typed_obj(uri, taxonomy_terms):
    # Data and format terms also carry their subClassOf ancestry. APE treats
    # a tool output annotated with a general type as producing any more
    # specific type below it (e.g. ProteinProphet's "XML" output feeds
    # PTMProphet's "pepXML" input), so the hierarchy is needed to see which
    # slots connect -- the same raw edam.owl facts APE reads.
    obj = term_obj(uri)
    obj["ancestors"] = [term_obj(a) for a in ancestors(URIRef(uri)) if a in taxonomy_terms]
    return obj

tools = []
for t in tool_annotations["functions"]:
    operations = [operation_obj(uri) for uri in t["taxonomyOperations"]]
    inputs = [
        {
            "data": [typed_obj(u, data_terms) for u in slot["data_0006"]],
            "format": [typed_obj(u, format_terms) for u in slot["format_1915"]],
        }
        for slot in t["inputs"]
    ]
    outputs = [
        {
            "data": [typed_obj(u, data_terms) for u in slot["data_0006"]],
            "format": [typed_obj(u, format_terms) for u in slot["format_1915"]],
        }
        for slot in t["outputs"]
    ]
    tools.append({
        "id": t["id"],
        "label": t["label"],
        "operations": operations,
        "inputs": inputs,
        "outputs": outputs,
    })
def file_hash(path):
    # Content hash lets domain_ref.json record exactly which source
    # files it was built from, for reproducibility.
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

metadata = {
    "source_files": {
        "ontology_path": str(ONTOLOGY_PATH.relative_to(REPO_ROOT)),
        "tool_annotations_path": str(TOOL_ANNOTATIONS_PATH.relative_to(REPO_ROOT)),
    },
    "source_hashes": {
        "edam_owl_sha256": file_hash(ONTOLOGY_PATH),
        "bio_tools_fragment_sha256": file_hash(TOOL_ANNOTATIONS_PATH),
    },
    "taxonomy_roots": {
        "tools": "operation_0004",
        "data": "data_0006",
        "format": "format_1915",
    },
    "counts": {
        "tools": len(tools),
        "data_terms": len(data_ids),
        "format_terms": len(format_ids),
        "operation_terms": len(operation_ids),
        "term_labels": len(term_labels),
    },
}

domain_ref = {
    "metadata": metadata,
    "tools": tools,
    "data_terms": data_ids,
    "format_terms": format_ids,
    "operation_terms": operation_ids,
    "term_labels": term_labels, 
}

with open(OUTPUT_PATH, "w") as f:
    json.dump(domain_ref, f, indent=2)
