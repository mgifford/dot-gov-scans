# Contributing to `mgifford/dot-gov-scans`

Welcome! Thank you for your interest in contributing to **`mgifford/dot-gov-scans`**, a project that scans, validates, and catalogues US state and federal government accessibility statements and tracks longitudinal accessibility metrics across jurisdictions.

Accurate, transparent information on public accessibility statements and conformance trends helps researchers, advocates, and government teams understand how public services are progressing toward benchmarks such as WCAG 2.1 AA (and ADA Title II) while holding our own documentation, outputs, and interfaces to WCAG 2.2 AA standards. Whether you want to improve URL validation, expand jurisdiction coverage, refine reporting tools, write tests, improve documentation, or report an issue, your contributions are warmly welcome. Inspired by [The Good Docs Project](https://gitlab.com/tgdp/templates/-/blob/main/CONTRIBUTING.md), this guide helps you get started smoothly.

## Welcoming Contributors with Disabilities

People with disabilities bring vital lived experience, accessibility expertise, and practical perspective to this project. We actively welcome contributors who use screen readers (such as NVDA, JAWS, VoiceOver, or TalkBack), screen magnifiers or browser zoom, voice input, switch devices, keyboard-only navigation, or other assistive technologies and custom setups.

* **Work in Your Preferred Setup:** Use whatever code editor, terminal, browser, or assistive workflow works best for you. Contributions made via accessible text editors, keyboard-driven tools, screen readers, or the GitHub web interface are all welcome. You never need to disclose a disability to participate or ask for a documentation or workflow accommodation.
* **Report Barriers Early:** If any script, command, data format, issue template, or review step creates an accessibility barrier for you, please open an issue or reach out so we can fix it and make the project more accessible to everyone.
* **Accessibility as Quality:** We treat accessibility as an integral part of quality across our documentation, generated reports, and any web views—using clear structure, plain language, descriptive links, semantic markup, and accessible UI patterns.

## Table of Contents

1. [How to Set Up the Development Environment](#how-to-set-up-the-development-environment)
2. [Coding Standards and Style Guidelines](#coding-standards-and-style-guidelines)
3. [How to Report Bugs and Request Features](#how-to-report-bugs-and-request-features)
4. [How to Submit Changes (Pull Request Process)](#how-to-submit-changes-pull-request-process)
5. [Testing Requirements](#testing-requirements)
6. [Code Review Process](#code-review-process)
7. [Community Guidelines and Communication Channels](#community-guidelines-and-communication-channels)

## How to Set Up the Development Environment

`mgifford/dot-gov-scans` is primarily a Python data-pipeline and CLI repository—featuring async rate-limited URL validation (`src/services/url_validator.py`), validation report generation (`src/cli/generate_validation_report.py`), `pytest` test suites (`tests/`), structured data files (such as TOON seed files and SQLite metadata), and GitHub Actions workflows (such as `.github/workflows/validate-urls-batch.yml`).

### Prerequisites

* A [GitHub](https://github.com/) account.
* [Git](https://git-scm.com/) installed on your machine.
* **Python 3** (check `pyproject.toml`, `requirements.txt`, or `.github/workflows/` for the exact supported version) with `pip` and `venv`.
* A code editor or IDE, a terminal, and a web browser along with any assistive technologies or magnification tools you use.

### Local Setup Steps

1. **Fork the repository** at `https://github.com/mgifford/dot-gov-scans` to your GitHub account.

2. **Clone your fork** locally and add `upstream` to track changes from `mgifford/dot-gov-scans`:

   ```bash
   git clone https://github.com/<your-username>/dot-gov-scans.git
   cd dot-gov-scans
   git remote add upstream https://github.com/mgifford/dot-gov-scans.git
   git fetch upstream
   ```

3. **Create a working branch** from your up-to-date default branch (`main`):

   ```bash
   git checkout -b feat/your-change-name
   ```

4. **Create and activate a virtual environment, then install dependencies:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   *(On Windows PowerShell, run `.venv\Scripts\Activate.ps1`.)*

   Install project and test dependencies according to the repository's setup files (for example, `pip install -e .` or `pip install -r requirements.txt` and `pytest`).

5. **Review repository docs and workflows** (`README.md`, `ACCESSIBILITY.md`, and `.github/workflows/`) before running scans so you are aware of rate limits, network requirements, and local test fixtures.

## Coding Standards and Style Guidelines

### Code, Data Pipeline, and CLI Guidelines

* **Write Clear, Maintainable Code:** Keep scanning, URL validation, data parsing, seed/database handling, and report generation modular and easy to read. Add comments explaining non-obvious logic, rate-limiting rules, edge cases, or data-model assumptions so contributors of all experience levels can follow along.
* **Respect External Sites and Data Rights:** When working with external URLs, seed lists, or government domains, honor `robots.txt` and applicable terms of service, enforce polite rate limiting and timeouts, avoid reproducing third-party content verbatim when linking and citing is appropriate, and ensure AI agents or automated scripts do not scrape or train on sources that prohibit it.
* **State Limitations Honestly:** Make sure pipelines, reports, and documentation clearly reflect what automated checks can and cannot determine—automated URL or rule checks do not replace manual review of statement content or full accessibility conformance testing.

### Documentation, Markup, and Accessibility Guidelines

* **Use Inclusive Language:** Use person-centered, respectful language aligned with W3C Web Accessibility Initiative (WAI) accessibility fundamentals.
* **Keep Markup and UI Accessible:** Use logical heading hierarchy without skipped levels, write descriptive link text (avoiding generic phrases like "click here"), format tables and code blocks cleanly, and ensure any HTML, tooltips, expandable controls, or reports conform to WCAG 2.2 AA principles (such as keyboard access, hoverable/dismissible/persistent tooltips where applicable, and non-color-only status indicators).
* **Review AI-Generated Contributions:** If you use AI coding assistants or agents, carefully review all generated code, tests, data, and documentation for accuracy, security, licensing compliance, and accessibility before submitting.

## How to Report Bugs and Request Features

Clear, well-structured issues help maintainers triage problems and plan improvements effectively.

### Before Submitting an Issue

* **Search existing issues** and check `README.md` and `ACCESSIBILITY.md` to see if the issue, jurisdiction gap, or idea has already been reported or documented.
* **Use available issue templates** in `.github/ISSUE_TEMPLATE/` if provided.

### Reporting a Bug or Data Discrepancy

Include:

* **Descriptive title:** Briefly summarize the bug or data issue.
* **Steps to reproduce:** List the exact CLI command, script, input data, or workflow steps needed to reproduce it.
* **Expected vs. actual behavior:** Explain what result or classification you expected versus what happened (including skipped, misclassified, or malformed statement data).
* **Environment details:** Include your OS, Python version, relevant script or workflow names, error logs/tracebacks, and—for any rendered report or UI issue—your browser, zoom level, and assistive technology setup.

### Requesting a Feature or Coverage Addition

Include:

* **Use case and motivation:** Describe the research, monitoring, workflow, or accessibility need this addresses.
* **Proposed solution:** Outline the desired behavior, CLI options, schema/data updates, report enhancements, or URL/jurisdiction additions.
* **Trade-offs and caveats:** Note any performance, rate-limiting, maintenance, or false-positive/false-negative considerations.

## How to Submit Changes (Pull Request Process)

1. **Keep PRs focused:** Scope each pull request to one cohesive change—such as a validator improvement, seed/data update, test case, or documentation fix—rather than bundling unrelated edits or unintended bulk data changes.
2. **Write clear commit messages:** Use clear, descriptive commit messages that explain why a change is being made.
3. **Sync with `upstream/main`:** Before opening or finalizing your PR, update your branch with changes from upstream:

   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

   *(If you merge `upstream/main` instead, keep the branch history and diff clean and easy to follow.)*

4. **Open a Pull Request** against `mgifford/dot-gov-scans`:
   * Describe **what** changed, **why** it matters, and any caveats or limitations.
   * Link related issues (for example, `Closes #12` or `Related to #8`).
   * Summarize the tests and checks you ran locally.
   * Engage constructively with review comments and push follow-up commits to your branch.

## Testing Requirements

Thorough testing helps catch regressions across URL validation, batch workflows, seed/database data, and generated reports:

* **Run `pytest`:** Run unit and integration tests locally before opening or updating a PR:

  ```bash
  python3 -m pytest tests/ -v
  ```

  Add or update tests whenever you modify validation logic, data transformations, CLI report generation, or fix a bug.

* **Check scripts and workflows:** Verify relevant scripts (such as `src/services/url_validator.py` and `src/cli/generate_validation_report.py`) and `.github/workflows/` configurations to ensure your changes work cleanly and do not break expected outputs.
* **Verify rendered output and accessibility:** If your changes affect Markdown documentation, generated reports, or any web/HTML output, check formatting and links, and test with keyboard navigation, zoom/magnification, and screen readers (such as NVDA, JAWS, VoiceOver, Orca, or TalkBack) when applicable.

## Code Review Process

Code reviews in `mgifford/dot-gov-scans` are collaborative, respectful, and focused on data accuracy, accessibility, and maintainability.

* **What reviewers check:** Correctness of scanning and validation logic, data integrity, clear code and documentation, test coverage, accessibility alignment, and absence of unintended side effects.
* **Response times:** Reviews take place alongside ongoing open-source and accessibility work, so feedback may take a few days or more. Feel free to leave a polite nudge if a PR has been waiting for a while.
* **Moving to merge:** Ask questions if any review note is unclear, push follow-up commits to your branch, and once checks pass and reviewers approve, a maintainer will merge the PR.

## Community Guidelines and Communication Channels

* **Code of Conduct:** All participants in `mgifford/dot-gov-scans` are expected to help maintain a welcoming, respectful, harassment-free, and inclusive environment free from discrimination or ableism. Please follow the project's Code of Conduct (or community standards such as the [Contributor Covenant](https://www.contributor-covenant.org/)) in all project spaces.
* **Communication Channels:**
  * **GitHub Issues:** Use for bug reports, data/coverage issues, feature requests, accessibility barriers, and general questions.
  * **GitHub Pull Requests:** Use for proposing changes to code, data, tests, or documentation and discussing specific implementation details.
  * **GitHub Repository:** Check `mgifford/dot-gov-scans` for active workflows, issues, discussions, and linked project resources.

Thank you for contributing to `mgifford/dot-gov-scans` and helping advance public web accessibility transparency!