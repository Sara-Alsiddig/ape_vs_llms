import json
from pathlib import Path
from tool_catalog import load_term_labels, catalog_text, load_tools, DOMAIN_REF_PATH

REPO_ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = REPO_ROOT / "specs"
# Use cases whose APE config uses a patched tool annotation file get the
# domain_ref built from that same file, so the LLMs see the tools APE searches over.
DOMAIN_REFS = {"No2_fixed": REPO_ROOT / "domain_ref" / "domain_ref_no2.json"}

TASK_FRAMING = """
You are designing a computational workflow for a proteomics data-analysis task. You will be given:
(1) a natural-language description of the scientific scenario,
(2) the required input and output data types,
(3) a set of constraints and general workflow rules the workflow must satisfy,
(4) a catalog of the exact tools available to you.

Design a workflow — an ordered sequence of tool invocations connected by data flow — that solves
the task using only the tools provided in the catalog below.
"""

CATALOG_READING_NOTES = """
Each tool below is listed with the operation(s) it performs and its required input/output slots.
A tool's "operations" list describes everything that tool is known to do — it performs all of
them together as one step, not a menu to choose from. Within one input or output slot, multiple
listed data/format options are alternatives — any one of them satisfies that slot, not all of
them at once. A tool with multiple separate input slots requires all of those slots to be
satisfied simultaneously (see rules on multi-input steps under Output Format below).

Each operation also carries an "ancestors" list: the broader operation terms it is a more
specific case of, taken from the EDAM ontology's subclass hierarchy. A tool that performs an
operation also counts as performing every one of that operation's ancestors, so a constraint
naming a broad operation is satisfied by any tool whose operation lists that term among its
ancestors.

Data and format terms in the input/output slots carry an "ancestors" list in the same way. A
tool output annotated with a general type can be any more specific type below it, and an input
slot accepts its listed type or any more specific one. So an output can feed an input when, for
both data and format, the two terms are the same or one appears among the other's ancestors —
e.g. an "XML" output can feed an input requiring "pepXML", because pepXML lists XML among its
ancestors. The same applies to the required workflow input and output above: "Data" and "Format"
are the roots of these hierarchies, so a required "Format" accepts any format.

"""

OUTPUT_SCHEMA_INSTRUCTIONS = """
Respond with a JSON object describing your workflow, using exactly this schema:

{  
"unsatisfiable": false,
"steps": [
    {"id": "step1", "tool": "<tool id>", "in": []},
    {"id": "step2", "tool": "<tool id>", "in": []},
    {"id": "step3", "tool": "<tool id>", "in": ["step1", "step2"]}
]
}

Rules:
- Each step must have a unique "id".
- "tool" must be one of the exact tool IDs listed in the catalog above (e.g. "comet", "msconvert") — do not invent tool IDs or substitute a tool's label for its id.
- "in" lists the ids of steps whose output feeds into this step. A step that consumes the workflow's initial input (nothing upstream) has an empty "in" list. A step can list more than one id in "in" when the tool it uses requires multiple inputs at once (e.g. step3 above, using a tool that needs both step1's and step2's outputs) — list every upstream step it depends on, not just one.
- If, after checking the catalog and constraints carefully, no valid workflow exists using only the tools listed, set "unsatisfiable" to true and "steps" to an empty list. 
- If a valid workflow exists, set "unsatisfiable" to false.
- Respond with only the JSON object — no extra commentary.
"""

# APE 2.6.0's own description of each constraint template
# from the jar (nl/uu/cs/ape/constraints/ConstraintFactory), so the JSON
# variant is told the same semantics APE uses. The bracket in prev_m is a bug fix:
# APE's "a previous operation" reads ambiguously, but APE enforces the
# immediately preceding step (see the NL sentence in constraint_to_sentence).
APE_CONSTRAINT_DEFINITIONS = {
    "use_m": "Use operation in the solution.",
    "nuse_m": "Do not use operation in the solution.",
    "prev_m": "If 1st operation is used, then we must have used 2nd operation as a previous operation in the sequence (i.e. immediately before it).",
    "depend_m": "If 1st operation is used, then we must have used 2nd operation prior to it.",
    "itn_m": "If 1st operation is used, then 2nd operation cannot be used subsequently.",
}

def constraint_definitions(constraints):
    # One definition line per constraint ID used in this spec, in order of
    # first appearance. An ID missing from the dict raises KeyError on purpose.
    ids = dict.fromkeys(c["constraintid"] for c in constraints)
    lines = [f'- "{i}": {APE_CONSTRAINT_DEFINITIONS[i]}' for i in ids]
    return (
        'Each "constraintid" names an APE constraint template, defined below. '
        '"1st" and "2nd" refer to the order of the entries in "parameters"; '
        "a parameter can name either an operation or a specific tool ID.\n"
        + "\n".join(lines)
    )


def load_spec(use_case_id):
    spec_path = SPECS_DIR / f"{use_case_id.lower()}.json"
    with open(spec_path) as f:
        return json.load(f)
    
def term_obj(short_id, term_labels):
    return {"id": short_id, "label": term_labels.get(short_id)}

def format_slot(slot, term_labels):
    return {
        "data": [term_obj(i, term_labels) for i in slot["data_0006"]],
        "format": [term_obj(i, term_labels) for i in slot["format_1915"]],
    }

def format_requirement(spec, term_labels):
    return {
        "inputs": [format_slot(slot, term_labels) for slot in spec["inputs"]],
        "outputs": [format_slot(slot, term_labels) for slot in spec["outputs"]],
    }

def workflow_rules(spec):
    # Settings APE applies to every solution (ape/configs/noX_config.json:
    # solution_length, use_workflow_input=all, use_all_generated_data=all),
    # stated so the LLMs work under the same rules.
    length = spec["solution_length"]
    return (
        f"- The workflow must have between {length['min']} and {length['max']} steps.\n"
        "- Every required workflow input must be used by at least one step.\n"
        "- Every output a step produces must be used, either as input to a later step or as the workflow's final output."
    )
    
def build_prompt(use_case_id, variant="json"):
    spec = load_spec(use_case_id)
    domain_ref_path = DOMAIN_REFS.get(use_case_id, DOMAIN_REF_PATH) 
    term_labels = load_term_labels(domain_ref_path)
    requirement = format_requirement(spec, term_labels)
    if variant == "json":
        constraints_text = (
            json.dumps(spec["constraints"], indent=2)
            + "\n\n" + constraint_definitions(spec["constraints"]))
    else:
        tools_by_id = {t["id"]: t for t in load_tools(domain_ref_path)}
        constraints_text = "\n".join(
            "- " + constraint_to_sentence(c, term_labels, tools_by_id)
            for c in spec["constraints"]
        )
    sections = [
        TASK_FRAMING,
        "## Scenario\n" + spec["nl_description"],
        "## Required Input/Output\n" + json.dumps(requirement, indent=2),
        "## Constraints\n" + constraints_text,
        "## Workflow Rules\n" + workflow_rules(spec),
        "## Available Tools\n" + CATALOG_READING_NOTES + "\n" + catalog_text(domain_ref_path),
        "## Output Format\n" + OUTPUT_SCHEMA_INSTRUCTIONS,
    ]
    return "\n\n".join(sections)

def describe_param(param_id, term_labels, tools_by_id):
    if param_id in tools_by_id:
        return f'tool "{tools_by_id[param_id]["label"]}"'
    return f'operation "{term_labels.get(param_id)}"'

def constraint_to_sentence(constraint, term_labels, tools_by_id):
    ids = [list(p.values())[0][0] for p in constraint["parameters"]]
    names = [describe_param(i, term_labels, tools_by_id) for i in ids]
    kind = constraint["constraintid"]
    if kind == "use_m":
        return f"The workflow must use a step for the {names[0]}."
    if kind == "nuse_m":
        return f"The workflow must not use any step for the {names[0]}."
    if kind == "prev_m":
        return f"If the {names[0]} is used, the {names[1]} must be used immediately before it, as the previous step in the workflow."
    if kind == "depend_m":
        return f"If the {names[0]} is used, the {names[1]} must be used earlier in the workflow, not necessarily immediately before it."
    if kind == "itn_m":
        return f"If the {names[0]} is used, the {names[1]} must not be used later in the workflow."
