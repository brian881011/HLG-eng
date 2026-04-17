"""
MongoDB persistence for HLG data (single-paper mode first).

Configure with MONGODB_URI and MONGODB_DB in the environment or Streamlit secrets.
"""

from __future__ import annotations

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

_SINGLE_PAPER_KIND = "single_paper"
_COLLECTION = "single_paper_hlg"


def _in_streamlit_app() -> bool:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        return get_script_run_ctx() is not None
    except Exception:
        return False


def _get_uri() -> Optional[str]:
    uri = os.environ.get("MONGODB_URI", "").strip()
    if uri:
        return uri
    if not _in_streamlit_app():
        return None
    try:
        import streamlit as st

        return (st.secrets.get("MONGODB_URI") or "").strip() or None
    except Exception:
        return None


def _get_db_name() -> str:
    name = os.environ.get("MONGODB_DB", "").strip()
    if name:
        return name
    if _in_streamlit_app():
        try:
            import streamlit as st

            return (st.secrets.get("MONGODB_DB") or "research_logic_graph").strip()
        except Exception:
            pass
    return "research_logic_graph"


def mongodb_configured() -> bool:
    return bool(_get_uri())


def _get_client():
    from pymongo import MongoClient

    uri = _get_uri()
    if not uri:
        raise RuntimeError("MONGODB_URI is not set")
    return MongoClient(uri, serverSelectionTimeoutMS=8000)


def _ensure_indexes(coll) -> None:
    coll.create_index([("kind", 1), ("created_at", -1)])


def save_single_paper_hlg(
    hlg_data: Dict[str, Any],
    *,
    title: Optional[str] = None,
    model: Optional[str] = None,
    eval_result: Optional[Dict[str, Any]] = None,
) -> str:
    """Insert single-paper HLG document. Returns inserted id as string."""
    client = _get_client()
    try:
        db = client[_get_db_name()]
        coll = db[_COLLECTION]
        _ensure_indexes(coll)
        doc: Dict[str, Any] = {
            "kind": _SINGLE_PAPER_KIND,
            "title": (title or "").strip() or None,
            "model": model,
            "created_at": datetime.now(timezone.utc),
            "hlg_data": hlg_data,
        }
        if eval_result is not None:
            doc["eval_result"] = eval_result
        result = coll.insert_one(doc)
        return str(result.inserted_id)
    finally:
        client.close()


def list_single_paper_summaries(limit: int = 30) -> List[Dict[str, Any]]:
    """Recent saves (lightweight, no embedded HLG)."""
    client = _get_client()
    try:
        db = client[_get_db_name()]
        coll = db[_COLLECTION]
        cursor = (
            coll.find({"kind": _SINGLE_PAPER_KIND}, {"hlg_data": 0, "eval_result": 0})
            .sort("created_at", -1)
            .limit(limit)
        )
        out = []
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            out.append(doc)
        return out
    finally:
        client.close()


def load_single_paper_document(doc_id: str) -> Optional[Dict[str, Any]]:
    """Full document including hlg_data and optional eval_result."""
    from bson import ObjectId
    from bson.errors import InvalidId

    client = _get_client()
    try:
        db = client[_get_db_name()]
        coll = db[_COLLECTION]
        try:
            oid = ObjectId(doc_id)
        except InvalidId:
            return None
        doc = coll.find_one({"_id": oid, "kind": _SINGLE_PAPER_KIND})
        if not doc:
            return None
        doc["_id"] = str(doc["_id"])
        return doc
    finally:
        client.close()


def format_summary_label(doc: Dict[str, Any]) -> str:
    """Human-readable line for selectbox."""
    created = doc.get("created_at")
    if isinstance(created, datetime):
        ts = created.strftime("%Y-%m-%d %H:%M UTC")
    else:
        ts = str(created or "?")
    title = doc.get("title") or "(untitled)"
    return f"{ts} — {title}"
