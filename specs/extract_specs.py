import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
def extract_spec(use_case_id):
    use_case_dir = REPO_ROOT / f"ape/APE_UseCases/MassSpectometry/{use_case_id}"
    config_path = use_case_dir / "config_original.json"
    constraints_path = use_case_dir / f"constraints_{use_case_id.lower()}.json"

    with open(config_path) as f:
        config = json.load(f)
    with open(constraints_path) as f:
        constraints_file = json.load(f)
        
    return {
        "id": use_case_id,
        "inputs": config["inputs"],
        "outputs": config["outputs"],
        "solution_length": config["solution_length"],
        "constraints": constraints_file["constraints"],
    }
    
SPECS_DIR = Path(__file__).resolve().parent

for i in range(1, 5):
    use_case_id = f"No{i}"
    output_path = SPECS_DIR / f"{use_case_id.lower()}.json"
    # Keep the hand-added fields (nl_description, nl_description_source):
    # only the fields extracted from APE's files are updated.
    old_spec = json.loads(output_path.read_text()) if output_path.exists() else {}
    spec = {**old_spec, **extract_spec(use_case_id)}
    with open(output_path, "w") as f:
        json.dump(spec, f, indent=2)
    print(f"wrote {output_path}")


# No2_fixed is our own variant of No2, not a use case from the paper: the same
# spec, but enrichment (operation_3501) only has to come somewhere after
# peptide identification (operation_3631), not immediately after it.
no2_fixed = json.loads((SPECS_DIR / "no2.json").read_text())
no2_fixed["id"] = "No2_fixed"
for constraint in no2_fixed["constraints"]:
    if constraint["constraintid"] == "prev_m" and constraint["parameters"][0] == {"operation_0004": ["operation_3501"]}:
        constraint["constraintid"] = "depend_m"
output_path = SPECS_DIR / "no2_fixed.json"
with open(output_path, "w") as f:
    json.dump(no2_fixed, f, indent=2)
print(f"wrote {output_path}")