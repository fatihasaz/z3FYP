"""
Supabase persistence layer
Writes pipeline results to the database as each agent completes.
All functions are fire-and-forget safe — DB errors are logged but never crash the pipeline.
"""

import os
import sys
import threading
from typing import Any, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

_client = None
_client_lock = threading.Lock()


def _get_client():
    """Lazy singleton Supabase client using the service role key."""
    global _client
    if _client is not None:
        return _client

    with _client_lock:
        if _client is not None:
            return _client
        try:
            from supabase import create_client
            url = os.getenv("SUPABASE_URL")
            key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

            if not url or not key:
                print("⚠️  Supabase: SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY not set — DB persistence disabled.",
                      file=sys.stderr)
                return None

            _client = create_client(url, key)
            return _client
        except Exception as e:
            print(f"⚠️  Supabase: client init failed — {e}", file=sys.stderr)
            return None


def _safe(fn_name: str, fn):
    """Run fn(), log any exception, return None on failure."""
    try:
        return fn()
    except Exception as e:
        print(f"⚠️  Supabase [{fn_name}]: {e}", file=sys.stderr)
        return None


# ─────────────────────────────────────────
# targets
# ─────────────────────────────────────────

def create_target(name: str, filename: str, source_code: str) -> Optional[str]:
    """Insert a target and return its UUID."""
    db = _get_client()
    if not db:
        return None

    def _run():
        row = db.table("targets").insert({
            "name": name,
            "filename": filename,
            "source_code": source_code,
        }).execute()
        return row.data[0]["id"]

    return _safe("create_target", _run)


# ─────────────────────────────────────────
# verification_runs
# ─────────────────────────────────────────

def create_run(target_id: str, iterations: int) -> Optional[str]:
    """Create a verification run row and return its UUID."""
    db = _get_client()
    if not db:
        return None

    def _run():
        row = db.table("verification_runs").insert({
            "target_id": target_id,
            "iterations": iterations,
            "status": "running",
        }).execute()
        return row.data[0]["id"]

    return _safe("create_run", _run)


def update_run_status(run_id: str, status: str,
                      total: Optional[int] = None, verified: Optional[int] = None,
                      violated: Optional[int] = None, errors: Optional[int] = None,
                      output_dir: str = None) -> None:
    db = _get_client()
    if not db or not run_id:
        return

    payload: Dict[str, Any] = {"status": status}
    if total is not None:
        payload["total_verifications"] = total
    if verified is not None:
        payload["verified_count"] = verified
    if violated is not None:
        payload["violated_count"] = violated
    if errors is not None:
        payload["error_count"] = errors
    if output_dir:
        payload["output_dir"] = output_dir
    if status in ("complete", "failed"):
        from datetime import datetime, timezone
        payload["completed_at"] = datetime.now(timezone.utc).isoformat()

    _safe("update_run_status",
          lambda: db.table("verification_runs").update(payload).eq("id", run_id).execute())


# ─────────────────────────────────────────
# code_analyses  (Agent 1)
# ─────────────────────────────────────────

def save_code_analysis(run_id: str, analysis: Dict) -> Optional[str]:
    db = _get_client()
    if not db or not run_id:
        return None

    def _run():
        row = db.table("code_analyses").insert({
            "run_id": run_id,
            "parse_success": bool(analysis.get("parse_success", False)),
            "function_count": len(analysis.get("functions", [])),
            "class_count": len(analysis.get("classes", [])),
            "analysis_data": analysis,
        }).execute()
        return row.data[0]["id"]

    return _safe("save_code_analysis", _run)


# ─────────────────────────────────────────
# specifications  (Agent 2)
# ─────────────────────────────────────────

def save_specifications(run_id: str, iteration: int, specs: Dict) -> Optional[str]:
    db = _get_client()
    if not db or not run_id:
        return None

    def _run():
        row = db.table("specifications").insert({
            "run_id": run_id,
            "iteration": iteration,
            "safety_properties": specs.get("safety_properties"),
            "preconditions": specs.get("preconditions"),
            "postconditions": specs.get("postconditions"),
            "invariants": specs.get("invariants"),
            "raw_specs": specs,
        }).execute()
        return row.data[0]["id"]

    return _safe("save_specifications", _run)


# ─────────────────────────────────────────
# z3_verifications  (Agent 3)
# ─────────────────────────────────────────

def save_z3_verification(run_id: str, iteration: int,
                          name: str, code: str,
                          file_path: str = None) -> Optional[str]:
    db = _get_client()
    if not db or not run_id:
        return None

    def _run():
        row = db.table("z3_verifications").insert({
            "run_id": run_id,
            "iteration": iteration,
            "verification_name": name,
            "z3_code": code,
            "line_count": len(code.splitlines()),
            "file_path": file_path,
        }).execute()
        return row.data[0]["id"]

    return _safe("save_z3_verification", _run)


# ─────────────────────────────────────────
# execution_results  (Agent 4)
# ─────────────────────────────────────────

def _result_type(result) -> str:
    """Map ExecutionResult fields to result_type enum."""
    if not result.success:
        return "error"
    if result.verification_passed is True:
        return "unsat"   # property holds — no counterexample
    if result.verification_passed is False:
        return "sat"     # counterexample found
    return "unknown"


def save_execution_result(run_id: str, z3_verification_id: Optional[str],
                           name: str, result) -> Optional[str]:
    db = _get_client()
    if not db or not run_id:
        return None

    counterexample = None
    if result.counterexample:
        counterexample = {"raw": result.counterexample}

    def _run():
        row = db.table("execution_results").insert({
            "run_id": run_id,
            "z3_verification_id": z3_verification_id,
            "verification_name": name,
            "success": result.success,
            "verification_passed": result.verification_passed,
            "result_type": _result_type(result),
            "output": result.output,
            "error_message": result.error,
            "counterexample": counterexample,
            "execution_time_ms": int(result.execution_time * 1000),
        }).execute()
        return row.data[0]["id"]

    return _safe("save_execution_result", _run)


# ─────────────────────────────────────────
# feedback_analyses  (Agent 5)
# ─────────────────────────────────────────

def save_feedback_analysis(run_id: str, iteration: int, feedback: Dict) -> Optional[str]:
    db = _get_client()
    if not db or not run_id:
        return None

    def _run():
        row = db.table("feedback_analyses").insert({
            "run_id": run_id,
            "iteration": iteration,
            "total_verifications": feedback.get("total_verifications", 0),
            "successful_executions": feedback.get("successful", 0),
            "execution_errors": feedback.get("errors", 0),
            "verified_properties": len(feedback.get("verified_properties", [])),
            "violated_properties": len(feedback.get("violated_properties", [])),
            "priority_issues": feedback.get("priority_issues"),
            "improvement_suggestions": feedback.get("improvement_suggestions"),
            "feedback_for_next": feedback.get("feedback_for_next"),
        }).execute()
        return row.data[0]["id"]

    return _safe("save_feedback_analysis", _run)


# ─────────────────────────────────────────
# reports  (Agent 6)
# ─────────────────────────────────────────

def save_report(run_id: str, target_name: str,
                content: str, file_path: str = None) -> Optional[str]:
    db = _get_client()
    if not db or not run_id:
        return None

    def _run():
        row = db.table("reports").insert({
            "run_id": run_id,
            "target_name": target_name,
            "content": content,
            "file_path": file_path,
        }).execute()
        return row.data[0]["id"]

    return _safe("save_report", _run)


# ─────────────────────────────────────────
# agents  (UI status updates)
# ─────────────────────────────────────────

def set_agent_status(agent_order: int, status: str) -> None:
    """Update the status badge for a given agent (by order 1-7)."""
    db = _get_client()
    if not db:
        return

    from datetime import datetime, timezone
    _safe("set_agent_status",
          lambda: db.table("agents")
                    .update({"status": status,
                             "updated_at": datetime.now(timezone.utc).isoformat()})
                    .eq("agent_order", agent_order)
                    .execute())


def reset_all_agents() -> None:
    """Set all agents back to idle at the start of a run."""
    db = _get_client()
    if not db:
        return

    from datetime import datetime, timezone
    _safe("reset_all_agents",
          lambda: db.table("agents")
                    .update({"status": "idle",
                             "updated_at": datetime.now(timezone.utc).isoformat()})
                    .execute())
