import json

from isomorphism_checker import check_llm_against_ape, load_ape_candidates


def chain_cwl(*tools):
    """Build a minimal APE-style CWL where each tool feeds the next."""
    lines = ["cwlVersion: v1.2", "class: Workflow", "steps:"]
    previous = "input_1"
    for i, tool in enumerate(tools, start=1):
        step = f"{tool}_{i:02d}"
        lines += [
            f"  {step}:",
            f"    run: add-path-to-the-implementation/http://edamontology.org/{tool}.cwl",
            "    in:",
            f"      {tool}_in_1: {previous}",
            f"    out: [{tool}_out_1]",
        ]
        previous = f"{step}/{tool}_out_1"
    return "\n".join(lines) + "\n"


def make_candidates(tmp_path):
    (tmp_path / "candidate_workflow_1.cwl").write_text(chain_cwl("msconvert", "comet"))
    (tmp_path / "candidate_workflow_2.cwl").write_text(chain_cwl("comet", "peptideprophet"))
    (tmp_path / "notes.txt").write_text("not a workflow")
    return tmp_path


def llm_chain(*tools):
    steps = []
    for i, tool in enumerate(tools, start=1):
        steps.append({"id": f"s{i}", "tool": tool, "in": [f"s{i - 1}"] if i > 1 else []})
    return {"steps": steps}


def test_load_only_cwl_files_sorted(tmp_path):
    names = [name for name, _ in load_ape_candidates(make_candidates(tmp_path))]
    assert names == ["candidate_workflow_1.cwl", "candidate_workflow_2.cwl"]


def test_matching_workflow_names_the_candidate(tmp_path):
    result = check_llm_against_ape(llm_chain("msconvert", "comet"), make_candidates(tmp_path))
    assert result == {"matched": True, "matched_candidates": ["candidate_workflow_1.cwl"]}


def test_non_matching_workflow(tmp_path):
    result = check_llm_against_ape(llm_chain("comet", "msconvert"), make_candidates(tmp_path))
    assert result == {"matched": False, "matched_candidates": []}


def test_malformed_workflow_reports_error(tmp_path):
    result = check_llm_against_ape({"steps": [{"id": "s1"}]}, make_candidates(tmp_path))
    assert result["matched"] is None
    assert result["error"].startswith("unparseable")


def test_accepts_path_to_json_file(tmp_path):
    cwl_dir = make_candidates(tmp_path)
    json_path = tmp_path / "llm_output.json"
    json_path.write_text(json.dumps(llm_chain("msconvert", "comet")))
    assert check_llm_against_ape(json_path, cwl_dir)["matched"] is True
