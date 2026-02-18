import json
from typing import Optional, List
import pandas as pd
import numpy as np
from datetime import datetime
from fastmcp import FastMCP
from metaflow import Flow, Run, Metaflow, namespace as mf_namespace, default_namespace

from contextlib import contextmanager

mcp = FastMCP(
    name="MetaflowInspector",
    instructions="""
    This server provides tools to interact with the Metaflow Client API.
    Use it to query flows, inspect runs, and retrieve artifacts and logs
    to understand and debug your Metaflow executions.
    All tools are namespace-aware. To search across all user namespaces,
    pass 'global' as the namespace argument.
    """
)

@contextmanager
def manage_namespace(namespace: Optional[str]):
    """A context manager to temporarily set the Metaflow namespace."""
    try:
        prepared_namespace = _prepare_namespace(namespace)
        if prepared_namespace != 'default':
            mf_namespace(prepared_namespace) 
        yield
    finally:
        default_namespace()

def _prepare_namespace(namespace: Optional[str]) -> Optional[str]:
    """
    Prepares the namespace string for the Metaflow client.
    - 'global' -> None (all user namespaces)
    - 'email@domain.com' -> 'user:email@domain.com'
    """
    if namespace is None:
        return 'default'
    if namespace == 'global':
        return None
    if namespace and '@' in namespace and not namespace.startswith('user:'):
        return f"user:{namespace}"
    return namespace

def _serialize_artifacts(data):
    """Helper to convert Metaflow data artifacts to a JSON-serializable dict."""
    result = {}
    for key, artifact in data.items():
        try:
            # Attempt to serialize the artifact to JSON.
            # This is a robust way to check for serializability.
            json.dumps(artifact)
            result[key] = artifact
        except (TypeError, OverflowError):
            # If the artifact is not JSON serializable, convert it to a string representation.
            # This is a fallback for complex objects like models, etc.
            if isinstance(artifact, pd.DataFrame):
                # Special handling for dataframes to provide more useful info
                result[key] = f"artifact<DataFrame>: {artifact.shape} shape"
            else:
                result[key] = f"artifact<{type(artifact).__name__}>: {str(artifact)}"
    return result


@mcp.tool
def list_flows(namespace: Optional[str] = None) -> list[str]:
    """
    Returns a list of all unique flow names that have been run.

    Args:
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        return [flow.id for flow in Metaflow().flows]

@mcp.tool
def list_runs(flow_name: str, namespace: Optional[str] = None, limit: int = 10) -> list[dict]:
    """
    Lists the most recent runs for a given flow.

    Args:
        flow_name: The name of the flow to inspect.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
        limit: The maximum number of runs to return. Defaults to 10.
    """
    with manage_namespace(namespace):
        flow = Flow(flow_name)
        runs = []
        for run in flow.runs():
            if len(runs) >= limit:
                break
            runs.append({
                "run_id": run.id,
                "status": "completed" if run.successful else "failed",
                "created_at": run.created_at.isoformat(),
                "finished_at": run.finished_at.isoformat() if run.finished_at else None,
            })
        return runs

@mcp.tool
def get_latest_successful_run(flow_name: str, namespace: Optional[str] = None) -> dict:
    """
    Finds the latest successfully completed run for a given flow.

    Args:
        flow_name: The name of the flow.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        run = Flow(flow_name).latest_successful_run
        if not run:
            return {"error": "No successful runs found for this flow."}
        return {
            "run_id": run.id,
            "status": "completed",
            "created_at": run.created_at.isoformat(),
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        }

def _get_run(flow_name: str, run_id: str) -> Run:
    """Helper to retrieve a Run object, handling 'latest_successful'."""
    if run_id == 'latest_successful':
        run = Flow(flow_name).latest_successful_run
        if not run:
            raise ValueError("No successful runs found for this flow.")
        return run
    return Run(f"{flow_name}/{run_id}")


@mcp.tool
def get_run_artifacts(
    flow_name: str, 
    run_id: str = 'latest_successful', 
    artifact_names: Optional[List[str]] = None, 
    namespace: Optional[str] = None
) -> dict:
    """
    Retrieves data artifacts from a specified run. If artifact_names is provided,
    it fetches and pretty-prints the requested artifacts. Otherwise, it lists all
    available artifacts.

    Args:
        flow_name: The name of the flow.
        run_id: The ID of the run. Defaults to 'latest_successful'.
        artifact_names: A list of specific artifact names to retrieve.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        try:
            run = _get_run(flow_name, run_id)
            if not artifact_names:
                return _serialize_artifacts(run.data._artifacts)
            else:
                results = {}
                for name in artifact_names:
                    try:
                        if hasattr(run.data, name):
                            artifact_data = getattr(run.data, name)
                            if isinstance(artifact_data, pd.DataFrame):
                                results[name] = artifact_data.head().to_markdown()
                            elif isinstance(artifact_data, np.ndarray):
                                results[name] = f"artifact<ndarray>: shape={artifact_data.shape}, dtype={artifact_data.dtype}, preview={artifact_data[:5]}"
                            elif isinstance(artifact_data, datetime):
                                results[name] = artifact_data.isoformat()
                            elif isinstance(artifact_data, (dict, list)):
                                results[name] = json.dumps(artifact_data, indent=4)
                            else:
                                try:
                                    json.dumps(artifact_data)
                                    results[name] = artifact_data
                                except (TypeError, OverflowError):
                                    results[name] = f"artifact<{type(artifact_data).__name__}>: Non-serializable"
                        else:
                            results[name] = "Artifact not found"
                    except ImportError as e:
                        results[name] = f"artifact<Unpicklable>: Requires module {e.name}"
                return results
        except ValueError as e:
            return {"error": str(e)}

@mcp.tool
def get_run_tags(
    flow_name: str,
    run_id: str = 'latest_successful',
    namespace: Optional[str] = None
) -> list[str]:
    """
    Retrieves the tags for a specified run.

    Args:
        flow_name: The name of the flow.
        run_id: The ID of the run. Defaults to 'latest_successful'.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        try:
            run = _get_run(flow_name, run_id)
            return list(run.tags)
        except ValueError as e:
            return [f"Error: {e}"]


@mcp.tool
def get_step_logs(flow_name: str, run_id: str, step_name: str, namespace: Optional[str] = None) -> str:
    """
    Fetches the combined stdout and stderr logs for a specific step within a run.

    Args:
        flow_name: The name of the flow.
        run_id: The ID of the run to inspect.
        step_name: The name of the step to get logs from.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        try:
            run = _get_run(flow_name, run_id)
            step = run[step_name]
            task = step.task
            if not task:
                return f"No task found for step '{step_name}'."
            return f"--- STDOUT ---\n{task.stdout}\n\n--- STDERR ---\n{task.stderr}"
        except (ValueError, KeyError) as e:
            return f"Error: {e}"

@mcp.tool
def list_run_steps(flow_name: str, run_id: str, namespace: Optional[str] = None) -> list[str]:
    """
    Lists the names of all steps for a given run.

    Args:
        flow_name: The name of the flow.
        run_id: The ID of the run to inspect.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        try:
            run = _get_run(flow_name, run_id)
            return [step.id for step in run.steps()]
        except ValueError as e:
            return [f"Error: {e}"]

@mcp.tool
def get_run_logs(flow_name: str, run_id: str, namespace: Optional[str] = None) -> str:
    """
    Fetches the combined stdout and stderr logs for all steps in a given run.

    Args:
        flow_name: The name of the flow.
        run_id: The ID of the run to inspect.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        try:
            run = _get_run(flow_name, run_id)
            logs = []
            for step in reversed(list(run.steps())):
                task = step.task
                if task:
                    logs.append(f"--- Logs for step: {step.id} ---\n")
                    logs.append(f"--- STDOUT ---\n{task.stdout}\n")
                    logs.append(f"--- STDERR ---\n{task.stderr}\n\n")
            return "".join(logs)
        except ValueError as e:
            return f"Error: {e}"


@mcp.tool
def get_step_durations(flow_name: str, run_id: str, namespace: Optional[str] = None) -> list[dict]:
    """
    Calculates the duration of each step in a given run.

    Args:
        flow_name: The name of the flow.
        run_id: The ID of the run to inspect.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
    """
    with manage_namespace(namespace):
        try:
            run = _get_run(flow_name, run_id)
            durations = []
            for step in run.steps():
                task = step.task
                if task and task.finished_at:
                    duration = task.finished_at - task.created_at
                    durations.append({
                        "step": step.id,
                        "duration_seconds": duration.total_seconds()
                    })
                else:
                    durations.append({
                        "step": step.id,
                        "duration_seconds": None
                    })
            return durations
        except ValueError as e:
            return [{"error": str(e)}]


@mcp.tool
def list_runs_by_tag(tags: list[str], flow_name: str, namespace: Optional[str] = None, limit: int = 10) -> list[dict]:
    """
    Finds all runs for a given flow that have a specific tag or tags.

    Args:
        tags: The tag or tags to filter runs by.
        flow_name: The name of the flow to inspect.
        namespace: The Metaflow namespace to use. Defaults to the user's namespace.
                   Pass 'global' to search all namespaces.
                   If an email address is provided, it will be formatted as 'user:email'.
        limit: The maximum number of runs to return. Defaults to 10.
    """
    with manage_namespace(namespace):
        runs = []
        
        def process_run(run):
            if len(runs) < limit:
                runs.append({
                    "flow_name": run.parent.id,
                    "run_id": run.id,
                    "status": "completed" if run.successful else "failed",
                    "created_at": run.created_at.isoformat(),
                    "finished_at": run.finished_at.isoformat() if run.finished_at else None,
                })

        flow = Flow(flow_name)
        for run in flow.runs(*tags):
            process_run(run)
            if len(runs) >= limit:
                break
        return runs

def main():
    mcp.run()

if __name__ == "__main__":
    main()