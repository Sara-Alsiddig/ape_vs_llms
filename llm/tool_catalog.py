import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOMAIN_REF_PATH = REPO_ROOT / "domain_ref" / "domain_ref.json"

def load_tools(domain_ref_path=DOMAIN_REF_PATH):
    with open(domain_ref_path) as f:
        domain_ref = json.load(f)
    return domain_ref["tools"]

def load_term_labels(domain_ref_path=DOMAIN_REF_PATH):
    with open(domain_ref_path) as f:
        domain_ref = json.load(f)
    return domain_ref["term_labels"]

def catalog_text(domain_ref_path=DOMAIN_REF_PATH):
    tools = load_tools(domain_ref_path)
    return json.dumps(tools, indent=2)