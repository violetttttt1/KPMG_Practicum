"""Portable entry point for the pinned Financial Explorer."""
import argparse
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
import json
import os
from pathlib import Path
import runpy
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
AGENT = ROOT / "vendor" / "agent"
SOURCES = [AGENT, ROOT / "vendor" / "rag", ROOT / "vendor" / "graphrag"]
CONFIG = {
    "RAG_CHROMA_DIR", "HF_HOME", "MSFT_FACT_DB_PATH", "NEO4J_URI",
    "NEO4J_USERNAME", "NEO4J_PASSWORD", "NEO4J_DATABASE",
    "KPMG_FULL_LEDGER_PATH", "APPROVED_USD_CAP",
}
CONFIG_PATHS = {"RAG_CHROMA_DIR", "HF_HOME", "MSFT_FACT_DB_PATH", "KPMG_FULL_LEDGER_PATH"}


def read_config(path):
    path = path.expanduser().resolve()
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config.keys() - CONFIG:
        raise ValueError("Use the settings in demo.config.example.json")
    if any(not isinstance(value, str) for value in config.values()):
        raise ValueError("Configuration values must be strings")
    return {
        name: str((path.parent / Path(value).expanduser()).resolve())
        if name in CONFIG_PATHS and value else value
        for name, value in config.items()
    }


def check_dependencies(mode):
    lock = ROOT / ("requirements-smoke.txt" if mode == "smoke" else "requirements-live.txt")
    for line in lock.read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            name, expected = line.split("==")
            if version(name) != expected:
                raise ValueError(f"{name} must be {expected}. Install {lock.name} first.")
    if mode != "smoke":
        check_dependencies("smoke")


def live_settings(config):
    for name in CONFIG - {"KPMG_FULL_LEDGER_PATH", "APPROVED_USD_CAP"}:
        if not config.get(name):
            raise ValueError(f"Set {name} in your private configuration")
    if not config["NEO4J_URI"].startswith(("neo4j+s://", "bolt+s://")):
        raise ValueError("Use the approved TLS-verifying Neo4j URI and a read-only account")
    index = Path(config["RAG_CHROMA_DIR"])
    meta = json.loads((index / "meta.json").read_text())
    if (meta.get("index_version") != "3abed1490b13"
            or meta.get("hnsw_persisted") is not True
            or not meta.get("embedder", "").startswith("st:")
            or not (index / "chroma.sqlite3").is_file()):
        raise ValueError("Use the approved persisted Full233 index and local embedding model")
    if not Path(config["MSFT_FACT_DB_PATH"]).is_file() or not Path(config["HF_HOME"]).is_dir():
        raise ValueError("Set the approved DuckDB file and embedding cache directory")
    os.environ.update({name: config[name] for name in CONFIG - {"KPMG_FULL_LEDGER_PATH", "APPROVED_USD_CAP"}})
    os.environ.update(
        RAG_BACKEND="chroma", KPMG_RAG_BACKEND="real", KPMG_GRAPHRAG_ENABLED="1",
        GRAPHRAG_COMMIT="2393729c30056454d39bea7ebe4e07bfc43a7186",
        KPMG_COVERAGE_PRECHECK="1", KPMG_GRAPHRAG_USECASES_ENABLED="1",
        KPMG_RISK_COMPARISON_ENABLED="1", KPMG_GRAPH_OWNERSHIP_ENABLED="1",
        RAG_LOG_DIR=str(index.parent / "private-rag-logs"),
    )


def budget_settings(config):
    cap = Decimal(config.get("APPROVED_USD_CAP", ""))
    if not cap.is_finite() or not Decimal("0") < cap <= Decimal("0.10"):
        raise ValueError("Enter a separately approved personal cap of up to USD 0.10")
    limit = cap * 1_000_000_000
    if limit != limit.to_integral_value():
        raise ValueError("Budget cap supports at most nine decimal places")
    if not config.get("KPMG_FULL_LEDGER_PATH"):
        raise ValueError("Set your approved persistent personal ledger path")
    from rehearsal_budget import RehearsalBudget
    RehearsalBudget.LIMIT = int(limit)
    return RehearsalBudget, Path(config["KPMG_FULL_LEDGER_PATH"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("smoke", "retrieval", "full"))
    parser.add_argument("--config", type=Path)
    parser.add_argument("--port", type=int, default=8793)
    parser.add_argument("--check", action="store_true", help="Check setup without opening any database or calling a model")
    parser.add_argument("--authorized", action="store_true", help="Confirm separately approved personal Full-mode access and spend")
    parser.add_argument("--init-ledger", action="store_true", help="One-time setup for a newly approved user with zero prior spend")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535 or args.port in {8778, 8791}:
        parser.error("Choose a demo port other than the reserved 8778 and 8791")
    if args.init_ledger and (args.mode != "full" or args.check):
        parser.error("--init-ledger requires full mode without --check")
    if args.mode != "smoke" and not args.config:
        parser.error("Supply a private --config file for live retrieval or Full mode")
    if args.mode == "full" and not args.check and not args.authorized:
        parser.error("Full mode requires separate approval and --authorized")
    if sys.version_info[:2] != (3, 14):
        parser.error("Use Python 3.14 (validated runtime: 3.14.7)")

    key = os.environ.pop("OPENAI_API_KEY", "")
    for name in tuple(os.environ):
        if name.startswith(("KPMG_", "RAG_", "NEO4J_", "HF_", "HUGGINGFACE_", "LANGCHAIN_", "LANGSMITH_", "OPENAI_", "CHROMA_")):
            del os.environ[name]
    os.environ.pop("MSFT_FACT_DB_PATH", None)
    os.environ.pop("SCOPE_GATE_DISABLED", None)
    os.environ.update(
        KPMG_EXPLORER_HTML=str(AGENT / "demo/risk-visualization/explorer.html"),
        KPMG_QUERY_LLM_ENABLED="0", KPMG_ANSWER_ENABLED="0", KPMG_RAG_BACKEND="mock",
        KPMG_GRAPHRAG_ENABLED="0", KPMG_GRAPHRAG_BACKEND="python",
        CYPHER_ARM_ENABLED="0", KPMG_TOOL_SELECTION="auto", KPMG_CAPABILITY_ROUTING_ENABLED="0",
        KPMG_QUERY_DEADLINE_SECONDS="25", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
        ANONYMIZED_TELEMETRY="FALSE", LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false",
    )
    sys.path[:0] = [str(path) for path in (*SOURCES, AGENT / "scripts")]
    os.chdir(AGENT)
    os.umask(0o077)
    config = read_config(args.config) if args.config else {}
    check_dependencies(args.mode)
    import api.main  # Confirm that the frozen API and its dependencies import.

    if args.mode != "smoke":
        live_settings(config)
        import certifi
        import chromadb
        import duckdb
        import neo4j
        import sentence_transformers
        import rag.retrieve
        os.environ["SSL_CERT_FILE"] = certifi.where()

    if args.mode == "full":
        ledger, path = budget_settings(config)
        if args.init_ledger:
            try:
                with path.open("x"):
                    pass
            except FileExistsError:
                raise ValueError("Ledger already exists. Preserve and reuse it.") from None
            ledger(path, 0)
            print("Personal ledger initialized. Keep this file for all restarts.")
            return
        if not path.is_file() or not path.stat().st_size:
            raise ValueError("Use your existing approved ledger or approved one-time initialization")
        if not args.check:
            if not key.strip() or not all(33 <= ord(char) <= 126 for char in key.strip()):
                raise ValueError("Load your approved OPENAI_API_KEY privately")
            if ledger(path).total() >= ledger.LIMIT:
                raise ValueError("The approved personal budget is exhausted")
            os.environ.update(
                OPENAI_API_KEY=key.strip(), OPENAI_BASE_URL="https://us.api.openai.com/v1",
                KPMG_QUERY_LLM_ENABLED="1", KPMG_ANSWER_ENABLED="1",
                KPMG_QUERY_LLM_MODEL="gpt-5-mini", KPMG_ANSWER_MODEL="gpt-5-mini",
                KPMG_QUERY_LLM_TIMEOUT="8", KPMG_ANSWER_TIMEOUT="16", KPMG_ANSWER_MAX_ATTEMPTS="1",
                KPMG_FULL_LEDGER_PATH=str(path), KPMG_FULL_USAGE_PATH=str(path.parent / f"usage-{uuid4().hex}.jsonl"),
                KPMG_FULL_MAX_PAYLOAD="40000", KPMG_FULL_MAX_OUTPUT="2048",
                KPMG_LOCAL_FULL_PORT=str(args.port),
            )
            runpy.run_path(str(AGENT / "scripts/serve_bounded_full_mode.py"), run_name="__main__")
            return

    if args.check:
        print(f"{args.mode} setup check passed. No databases or model endpoints contacted.")
        return
    import uvicorn
    uvicorn.run(api.main.app, host="127.0.0.1", port=args.port, limit_concurrency=5)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, InvalidOperation, OSError, ImportError) as exc:
        sys.exit(f"Demo setup: {exc}")
