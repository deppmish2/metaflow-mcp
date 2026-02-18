# Metaflow Inspector

[![Python Version](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)

A command-line tool for inspecting and debugging [Metaflow](https://metaflow.org/) executions.

## Overview

Metaflow Inspector provides a simple and powerful way to interact with the Metaflow Client API directly from your terminal. It leverages the `fastmcp` library to create a local server that exposes a set of tools for exploring flows, runs, artifacts, and logs. This allows you to quickly diagnose issues, understand your data, and get a clear picture of your Meta-flow executions without leaving the command line.

## Features

*   **Inspect Flows and Runs:** List all available flows and their runs.
*   **Analyze Artifacts:** Retrieve and inspect data artifacts from any run.
*   **View Logs:** Fetch logs for specific steps or entire runs.
*   **Filter by Tags:** Find runs with specific tags to quickly narrow down your search.
*   **Namespace Aware:** Seamlessly switch between user namespaces or search globally.

## Installation

This project uses `uv` for dependency management.

1.  **Clone the repository:**
    ```bash
    git clone <your-repo-url>
    cd outerbounds-mcp
    ```

2.  **Sync the virtual environment:**
    ```bash
    uv sync
    ```

3.  **Install the project in editable mode:**
    ```bash
    uv tool install --editable .
    ```

4.  **Add the inspector to the Gemini MCP:**
    ```bash
    gemini mcp add metaflow-inspector metaflow-inspector
    ```

## Usage

To start the Metaflow Inspector server, run the following command:

```bash
metaflow-inspector
```

This will start a local server. You can then connect to it with your preferred MCP client to access the available tools.

## Available Tools

The following tools are available through the `metaflow-inspector` server:

*   `list_flows`: Returns a list of all unique flow names that have been run.
*   `list_runs`: Lists the most recent runs for a given flow.
*   `get_latest_successful_run`: Finds the latest successfully completed run for a given flow.
*   `get_run_artifacts`: Retrieves data artifacts from a specified run. If a list of artifact names is provided, it fetches and pretty-prints the requested artifacts.
*   `get_step_logs`: Fetches the combined stdout and stderr logs for a specific step within a run.
*   `list_run_steps`: Lists the names of all steps for a given run.
*   `get_run_logs`: Fetches the combined stdout and stderr logs for all steps in a given run.
*   `list_runs_by_tag`: Finds all runs for a given flow that have a specific tag or tags.

## Example User Queries

When the `metaflow-inspector` server is running, an AI agent in a chat client can use its tools to answer questions. Here are some examples based on real user interactions:

**1. Get logs for a specific run**

*   **User Query:** "Get the logs for 3048 ModelFlow"
*   **AI Action:**
    ```python
    get_run_logs(flow_name="ModelFlow", run_id="3048")
    ```

**2. Use a different namespace**

*   **User Query:** "That didn't work. Can you try the global namespace?"
*   **AI Action:**
    ```python
    get_run_logs(flow_name="ModelFlow", run_id="3048", namespace="global")
    ```

**3. Filter runs by multiple tags**

*   **User Query:** "Get the last 3 successful runs of the flow ModelFlow tagged user:jelena.saric@billie.io and model:europe in the global namespace"
*   **AI Action:**
    ```python
    list_runs_by_tag(
        flow_name="ModelFlow",
        tags=["user:jelena.saric@billie.io", "model:europe"],
        namespace="global"
    )
    ```
    *(The AI would then filter for successful runs and get the logs for the top 3)*

**4. Get a specific artifact from the latest successful run**

*   **User Query:** "Can you show me the `final_results_df` artifact from the latest successful `IngestionFlow`?"
*   **AI Action:**
    ```python
    get_run_artifacts(
        flow_name="IngestionFlow", 
        run_id="latest_successful", 
        artifact_names=["final_results_df"]
    )
    ```

**5. Get logs for a specific step**

*   **User Query:** "My ModelFlow run 4745 has an issue. Can you show me the logs for the `evaluate_model` step?"
*   **AI Action:**
    ```python
    get_step_logs(flow_name="ModelFlow", run_id="4745", step_name="evaluate_model")
    ```

## Development

The development workflow for this project relies on the Gemini CLI, which is used to interact with the `metaflow-inspector` server. If you don't have it installed, you can add it globally via npm:

```bash
npm install -g @google/gemini-cli
```

This project follows a simple iterative development loop:

1.  **Modify Code:** Make changes to the Python source code, primarily in `metaflow_inspector.py`.
2.  **Sync Environment:** If you change dependencies in `pyproject.toml`, run `uv sync`.
3.  **Restart Server:** Manually stop and restart the `metaflow-inspector` server for your changes to take effect.
4.  **Test:** Use an MCP client to execute the modified or newly added tools to verify they work as expected.

## Contributing

Contributions are welcome! Please feel free to open an issue or submit a pull request.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
