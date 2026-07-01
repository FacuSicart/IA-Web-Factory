"""
Execution Engine — executes a PipelineDefinition step by step.

Responsibilities:
- Set up structured logging for the run.
- Resolve each step's agent class via AgentRegistry.
- Run pre-check (required artifacts exist), execute the agent,
  and run post-validation (produced artifacts pass JSON Schema).
- Write pipeline_result.json via try/finally (always, even on failure).
- Raise PipelineError if any enabled step fails and stop_on_error is true.

The Execution Engine never imports agent classes directly.
"""
from __future__ import annotations

import json
import logging
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import core.agent_registry as agent_registry
from core.errors import ArtifactValidationError, PipelineError
from core.pipeline_loader import PipelineDefinition, StepDefinition
from core.schema_validator import validate_artifact_file


ARTIFACTS_DIR = Path("output/artifacts")
LOGS_DIR = Path("logs")


# ---------------------------------------------------------------------------
# Workspace-aware path helpers (fall back to legacy paths when no workspace)
# ---------------------------------------------------------------------------

def _get_artifacts_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().artifacts_path
    except Exception:
        return ARTIFACTS_DIR


def _get_logs_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().logs_path
    except Exception:
        return LOGS_DIR


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _elapsed(started_iso: str) -> float:
    start = datetime.fromisoformat(started_iso)
    return round((datetime.now(timezone.utc) - start).total_seconds(), 3)


def _setup_logger(log_level: str = "INFO") -> tuple[logging.Logger, Path]:
    logs_dir = _get_logs_dir()
    logs_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = logs_dir / f"run-{timestamp}.log"

    logger = logging.getLogger(f"aiwf.run.{timestamp}")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    logger.propagate = False

    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(fmt)
    logger.addHandler(handler)

    return logger, log_path


def _close_logger(logger: logging.Logger) -> None:
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)


def _init_pipeline_result(pipeline: PipelineDefinition, enabled_steps: list[StepDefinition]) -> dict:
    return {
        "pipeline_name": pipeline.name,
        "pipeline_version": pipeline.version,
        "status": "running",
        "started_at": _now_iso(),
        "finished_at": None,
        "duration_seconds": 0.0,
        "steps_total": len(enabled_steps),
        "steps_executed": 0,
        "steps_failed": 0,
        "failed_step": None,
        "failure_reason": None,
        "qa_passed": None,
        "warnings": [],
        "steps": [],
    }


def _write_pipeline_result(pipeline_result: dict, logger: logging.Logger | None = None) -> None:
    try:
        artifacts_dir = _get_artifacts_dir()
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        path = artifacts_dir / "pipeline_result.json"
        path.write_text(
            json.dumps(pipeline_result, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        if logger:
            logger.info(f"Pipeline result written: {path}")
    except Exception as exc:
        print(f"WARNING: Could not write pipeline_result.json: {exc}", file=sys.stderr)
        if logger:
            logger.warning(f"Could not write pipeline_result.json: {exc}")


# ---------------------------------------------------------------------------
# Execution Engine
# ---------------------------------------------------------------------------

class ExecutionEngine:

    def run(self, pipeline: PipelineDefinition, config: dict) -> dict:
        """Execute *pipeline* and return the pipeline_result dict on success.

        Raises PipelineError on step failure (after writing pipeline_result.json).
        pipeline_result.json is always written — success or failure.
        """
        logger, log_path = _setup_logger(config.get("log_level", "INFO"))
        logger.info("=== AI Web Factory MVP — Pipeline Start ===")
        logger.info(f"Pipeline: {pipeline.name} v{pipeline.version}")
        logger.info(
            f"Config: stop_on_error={config.get('stop_on_error', True)}"
            f"  log_level={config.get('log_level', 'INFO')}"
        )

        enabled_steps = pipeline.enabled_steps
        pipeline_result = _init_pipeline_result(pipeline, enabled_steps)
        pipeline_error: PipelineError | None = None

        try:
            for i, step_def in enumerate(enabled_steps):
                step_result = self._run_step(step_def, i + 1, len(enabled_steps), logger)
                pipeline_result["steps"].append(step_result)
                pipeline_result["steps_executed"] += 1

                if step_result["status"] != "success":
                    pipeline_result["steps_failed"] += 1

                    if config.get("stop_on_error", True):
                        pipeline_result["failed_step"] = step_def.id
                        pipeline_result["failure_reason"] = step_result["error"]
                        pipeline_error = PipelineError(
                            step_id=step_def.id,
                            agent=step_def.agent,
                            reason=step_result["error"] or "Unknown error",
                        )
                        logger.error(
                            f"Pipeline stopped at step '{step_def.id}': "
                            f"{step_result['error']}"
                        )
                        break

            if pipeline_error is None:
                pipeline_result["status"] = "success"
                qa_path = _get_artifacts_dir() / "qa_report.json"
                if qa_path.exists():
                    try:
                        qa_data = json.loads(qa_path.read_text(encoding="utf-8"))
                        pipeline_result["qa_passed"] = qa_data.get("passed")
                        for issue in qa_data.get("issues", []):
                            if issue.get("severity") == "warning":
                                pipeline_result["warnings"].append(
                                    issue.get("message", "")
                                )
                    except Exception:
                        pass
                logger.info("=== Pipeline completed successfully ===")

        except Exception as exc:
            pipeline_result["status"] = "failed"
            pipeline_result["failure_reason"] = (
                f"Engine error: {type(exc).__name__}: {exc}"
            )
            logger.exception("Unexpected error in execution engine")
            pipeline_error = PipelineError("engine", "ExecutionEngine", str(exc))

        finally:
            if pipeline_error is not None:
                pipeline_result["status"] = "failed"

            finished = datetime.now(timezone.utc)
            started = datetime.fromisoformat(pipeline_result["started_at"])
            pipeline_result["finished_at"] = finished.isoformat()
            pipeline_result["duration_seconds"] = round(
                (finished - started).total_seconds(), 3
            )
            _write_pipeline_result(pipeline_result, logger)
            logger.info(
                f"Total duration: {pipeline_result['duration_seconds']}s  "
                f"Status: {pipeline_result['status']}"
            )
            _close_logger(logger)

        if pipeline_error is not None:
            print(f"\nReason:\n{pipeline_result['failure_reason']}\n")
            print(f"Full details:\n{log_path}\n")
            raise pipeline_error

        return pipeline_result

    def _run_step(
        self,
        step_def: StepDefinition,
        step_num: int,
        total_steps: int,
        logger: logging.Logger,
    ) -> dict:
        step_result: dict = {
            "id": step_def.id,
            "agent": step_def.agent,
            "status": "running",
            "started_at": None,
            "finished_at": None,
            "duration_seconds": 0.0,
            "produced_artifacts": list(step_def.produces),
            "validated_artifacts": [],
            "warnings": [],
            "error": None,
        }

        label = f"[{step_num}/{total_steps}] {step_def.agent}"
        print(f"{label}...", end=" ", flush=True)
        logger.info(f"--- Step {step_num}/{total_steps}: {step_def.agent} ---")

        # Pre-check: all required input artifacts must exist before the agent runs.
        for required in step_def.requires:
            if not (_get_artifacts_dir() / required).exists():
                msg = f"Missing required artifact: {required}"
                step_result.update(
                    status="failed",
                    error=msg,
                    started_at=_now_iso(),
                    finished_at=_now_iso(),
                )
                logger.error(f"[{step_def.id}] Pre-check failed — {msg}")
                print("FAILED (0.00s)")
                return step_result

        started_iso = _now_iso()
        step_result["started_at"] = started_iso

        # Resolve agent class from registry and execute.
        agent_result = None
        try:
            agent_class = agent_registry.resolve(step_def.agent)
            agent_result = agent_class().run()
        except ArtifactValidationError as exc:
            step_result.update(
                status="failed",
                error=str(exc),
                finished_at=_now_iso(),
                duration_seconds=_elapsed(started_iso),
            )
            logger.error(f"[{step_def.id}] Artifact validation error: {exc}")
            logger.debug(traceback.format_exc())
            print(f"FAILED ({step_result['duration_seconds']:.2f}s)")
            return step_result
        except Exception as exc:
            step_result.update(
                status="failed",
                error=f"{type(exc).__name__}: {exc}",
                finished_at=_now_iso(),
                duration_seconds=_elapsed(started_iso),
            )
            logger.error(
                f"[{step_def.id}] Unexpected exception — {type(exc).__name__}: {exc}"
            )
            logger.debug(traceback.format_exc())
            print(f"FAILED ({step_result['duration_seconds']:.2f}s)")
            return step_result

        # Post-validate: produced artifacts must exist and pass JSON Schema.
        for artifact in step_def.produces:
            try:
                validate_artifact_file(
                    _get_artifacts_dir() / artifact, producer=step_def.agent
                )
                step_result["validated_artifacts"].append(artifact)
                logger.info(f"  [validated] {artifact}")
            except ArtifactValidationError as exc:
                step_result.update(
                    status="failed",
                    error=str(exc),
                    finished_at=_now_iso(),
                    duration_seconds=_elapsed(started_iso),
                )
                logger.error(f"[{step_def.id}] Post-validation failed — {exc}")
                print(f"FAILED ({step_result['duration_seconds']:.2f}s)")
                return step_result

        # Collect QA warnings into the step result.
        if step_def.id == "qa_agent" and isinstance(agent_result, dict):
            for issue in agent_result.get("issues", []):
                if issue.get("severity") in ("warning", "error"):
                    step_result["warnings"].append(issue.get("message", ""))

        step_result.update(
            status="success",
            finished_at=_now_iso(),
            duration_seconds=_elapsed(started_iso),
        )
        logger.info(f"  [ok] Completed in {step_result['duration_seconds']}s")
        print(f"OK ({step_result['duration_seconds']:.2f}s)")
        return step_result
