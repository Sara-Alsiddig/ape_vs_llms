# Contributing to This Project

Thank you for your interest in contributing to this project!  
We compare how the workflow synthesis tool APE and two LLMs (ChatGPT and Claude) build proteomics workflows when given the same tools and specifications.

This guide will help you get started contributing code, data, documentation, or ideas.

---

## Before You Start

Please make sure to read our:

- [Code of Conduct](CONDUCT.md)
- [README.md](README.md) for project context

---

## How to Contribute

### Step 1: Fork This Repository

1. Click the **Fork** button in the top right of this repo’s GitHub page.
2. Clone your fork locally:

    ```bash
    git clone https://github.com/<your-username>/ape_vs_llms.git
    cd ape_vs_llms
    ```

---

### Step 2: Set Up Your Environment

1. Install the required tools: Python 3.12 and Java 17 (Java runs the APE jar).
2. Create and activate a virtual environment:

    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use: venv\Scripts\activate
    ```

3. Install required dependencies:

    ```bash
    pip install -r requirements.txt
    ```

---

### Step 3: Make Your Changes

Create a branch for your change:

```bash
git checkout -b your_branch_name
```

You can contribute by:

- Fixing bugs in the scripts
- Adding use cases or LLMs to the comparison
- Improving the prompts or the evaluation criteria

When you're ready to commit:

```bash
git add your-changed-files
git commit -m "fix: short description"
```
Make sure your commits are focused and easy to understand. And use the prefixes feat:, fix:, docs: or chore:.

---

### Step 4: Test Your Changes

Before pushing your changes:

- Run all scripts top-to-bottom.
- Ensure no new errors are introduced.
- Check that the outputs in results/ still look correct.
- Follow consistent formatting (use [PEP8](https://peps.python.org/pep-0008/) for Python).


---

### Step 5: Push and Create a Pull Request (PR)

1. Push your changes to your forked repository:

    ```bash
    git push origin your_branch_name
    ```

2. Go to the original repository on GitHub and open a **Pull Request**.

3. In your PR description, include:

- What you changed and why  
- Reference any related issues (e.g., `Closes #5`)  
- Example output, if relevant

A team member will review your PR and may request changes.

---

## Reporting Bugs or Suggesting Features

To report a bug or suggest an enhancement:

- Open an issue on GitHub.
- Use a clear and descriptive title.
- If it's a bug, provide detailed steps to reproduce it.
- Label the issue appropriately (e.g., `bug`, `enhancement`, `question`).

---


## License and Code of Conduct

- This project uses the [MIT License](LICENSE)
- All contributors must follow our [Code of Conduct](CONDUCT.md)


Thank You!

We appreciate your interest in improving this project!
Whether you're fixing a bug, adding new data, or improving documentation, your contributions are welcome and valued.

Feel free to open an issue if you’re not sure where to start — we’d love to help!
