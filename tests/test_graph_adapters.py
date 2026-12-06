from checker.graph_adapters import cwl_to_graph, graphs_match, llm_json_to_graph


def test_match_ignores_step_ids_and_order():
    a = {"steps": [
        {"id": "s1", "tool": "X", "in": []},
        {"id": "s2", "tool": "Y", "in": ["s1"]},
    ]}
    b = {"steps": [
        {"id": "b", "tool": "Y", "in": ["a"]},
        {"id": "a", "tool": "X", "in": []},
    ]}
    assert graphs_match(llm_json_to_graph(a), llm_json_to_graph(b))


def test_different_tool_does_not_match():
    a = {"steps": [
        {"id": "s1", "tool": "X", "in": []},
        {"id": "s2", "tool": "Y", "in": ["s1"]},
    ]}
    b = {"steps": [
        {"id": "s1", "tool": "X", "in": []},
        {"id": "s2", "tool": "Z", "in": ["s1"]},
    ]}
    assert not graphs_match(llm_json_to_graph(a), llm_json_to_graph(b))


def test_reversed_edge_does_not_match():
    a = {"steps": [
        {"id": "s1", "tool": "X", "in": []},
        {"id": "s2", "tool": "Y", "in": ["s1"]},
    ]}
    b = {"steps": [
        {"id": "s1", "tool": "X", "in": ["s2"]},
        {"id": "s2", "tool": "Y", "in": []},
    ]}
    assert not graphs_match(llm_json_to_graph(a), llm_json_to_graph(b))

MINI_CWL = """\

cwlVersion: v1.2
class: Workflow
inputs:
  input_1:
    type: File
steps:
  msConvert_01:
    run: add-path-to-the-implementation/http://edamontology.org/msconvert.cwl 
    in:
      msConvert_in_1: input_1
    out: [msConvert_out_1]
  Comet_02:
    run: add-path-to-the-implementation/http://edamontology.org/comet.cwl 
    in:
      Comet_in_1: msConvert_01/msConvert_out_1
    out: [Comet_out_1]
outputs:
  output_1:
    type: File
    outputSource: Comet_02/Comet_out_1
"""


def write_cwl(tmp_path, text=MINI_CWL):
    path = tmp_path / "candidate.cwl"
    path.write_text(text)
    return path


def test_cwl_tool_ids_are_stripped(tmp_path):
    graph = cwl_to_graph(write_cwl(tmp_path))
    tools = {data["tool"] for _, data in graph.nodes(data=True)}
    assert tools == {"msconvert", "comet"}


def test_cwl_edges_follow_data_flow(tmp_path):
    graph = cwl_to_graph(write_cwl(tmp_path))
    assert list(graph.edges) == [("msConvert_01", "Comet_02")]


def test_cwl_matches_equivalent_llm_json(tmp_path):
    cwl_graph = cwl_to_graph(write_cwl(tmp_path))
    llm = {"steps": [
        {"id": "s1", "tool": "msconvert", "in": []},
        {"id": "s2", "tool": "comet", "in": ["s1"]},
    ]}
    assert graphs_match(cwl_graph, llm_json_to_graph(llm))
