# APE vs LLMs

This project compares three ways of building bioinformatics workflows for proteomics (mass spectrometry) tasks:

- **APE** (Automated Pipeline Explorer), which synthesises workflows with a SAT solver from a tool ontology and logical constraints
- **ChatGPT** and **Claude**, which are given the same task, tools and constraints as a prompt

Each system works on four use cases (No1–No4). The LLM workflows are then compared with APE's: are they valid, do they use only real tools, do the data types connect, do they match an APE solution, and what do they cost? Domain experts rate only the valid workflows blind.

The full workflow, requirements and component overview are in [docs/requirements.md](docs/requirements.md).

## Repository structure

| Folder | Contents |
|--------|----------|
| `domain_ref/` | parser for the EDAM ontology and tool annotations |
| `specs/` | use-case specifications (No1–No4) |
| `ape/` | APE config generation and timing |
| `llm/` | prompt building and ChatGPT/Claude runners |
| `checker/` | graph conversion and isomorphism check |
| `eval/` | evaluation criteria and blind rating sheet |
| `results/` | APE and LLM outputs, `criteria_table.csv` |
| `docs/` | requirements and activity diagram |

## Requirements

- Python 3.12
- Java 17 (for APE)
- macOS (the APE timing script uses macOS `/usr/bin/time -l`)
- OpenAI and Anthropic API keys (only for generating new LLM workflows)

## Installation

1. Clone the repository and create a virtual environment:

   ```bash
   git clone https://github.com/Sara-Alsiddig/ape_vs_llms.git
   cd ape_vs_llms
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Get the APE use cases (not included in this repository):

   ```bash
   git clone https://github.com/sanctuuary/APE_UseCases.git ape/APE_UseCases
   git -C ape/APE_UseCases checkout c0880a862c39041f38ec6352309990c925797374
   ```

3. Download the APE 2.6.0 executable jar from the [APE releases](https://github.com/sanctuuary/APE/releases) and save it as `ape/APE-2.6.0-executable.jar`. Check that it's the right file:

   ```bash
   shasum -a 256 ape/APE-2.6.0-executable.jar
   # a8add954ba9807c1a2c3e30a8476eac475ba1b4d9b910f9bf6e6b533df67472e
   ```

4. Only if you want to query the LLMs: the runner goes through the University of Potsdam GPT.UP proxy, which needs the university VPN and a GPT.UP key. Store the key once in the macOS Keychain (`security add-generic-password -a "$USER" -s up_api_key -w`) and load it in every shell:

   ```bash
   export UP_API_KEY="$(security find-generic-password -a "$USER" -s up_api_key -w 2>/dev/null)"
   ```
   No1–No4 were queried through the providers' own APIs before the switch; No2_fixed went through the proxy (same model versions and settings, served via Azure).

## Usage

Run the steps in this order from the repository root:

```bash
python domain_ref/parser.py          # 1. parse ontology + tool annotations (No2_fixed: python domain_ref/parser.py ape/bio.tools_fragment_no2.json domain_ref/domain_ref_no2.json)
python specs/extract_specs.py        # 2. extract use-case specs # 2. extract use-case specs (keeps the hand-added scenario texts; also writes our No2_fixed variant)
python ape/ape_config.py             # 3. write APE configs
java -jar ape/APE-2.6.0-executable.jar ape/configs/no1_config.json   # 4. run APE (repeat for no2–no4)
python llm/run_experiments.py        # 5. query ChatGPT and Claude (80 API calls)
python eval/criteria.py              # 6. compute evaluation criteria
python eval/build_rating_sheet.py    # 7. build the blind rating sheet
```

Optional: `python ape/time_ape.py [use_case ...]` measures APE runtimes (all use cases if none are named; the other rows in `results/ape_timing.json` are kept), and `python llm/run_experiments.py dry_run` writes the prompts without calling any API.

## Reproducing the results

All LLM outputs and APE's workflow files (CWL, figures) are committed in `results/`. So steps 6 and 7 can be rerun without API keys or APE, and they should produce the same `results/criteria_table.csv` and `eval/rating/` files.

To regenerate the outputs themselves:

- **APE** (step 4) is deterministic for a given configuration. No2 has no solution (UNSAT), so it produces no CWL files. No2_fixed is our own variant of No2, not a use case from the paper: gprofile_r accepts a Gene ID or protein names (`ape/bio.tools_fragment_no2.json`), and `depend_m` replaces `prev_m`. With these changes APE finds solutions.
- **LLMs** (step 5) are not deterministic, so new runs will differ. The runner skips runs that already exist, so delete `results/noX/llm/` first to start fresh. The model ID of every response is saved in its `runN.meta.json`.

## Tests

Run the automated tests with `python -m pytest`. Two smoke checks are also available:

```bash
python checker/check_graph_roundtrip.py
python checker/isomorphism_checker.py
```

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report issues and propose changes. Everyone taking part must follow our [Code of Conduct](CONDUCT.md).

## License

This project is licensed under the [MIT License](LICENSE).