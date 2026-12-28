from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import HTTPException, Request

REPO_ROOT = Path(__file__).resolve().parent.parent
FIREBASE_CONFIG_PATH = REPO_ROOT / "firebase-applet-config.json"

# Single bootstrapped owner account for this private channel studio
ALLOWED_OWNER_EMAIL = os.getenv("OWNER_EMAIL", "lasithhipg@gmail.com").strip().lower()

_admin_app: Any = None
_firestore_db: Any = None


def load_firebase_client_config() -> dict[str, Any]:
    if not FIREBASE_CONFIG_PATH.exists():
        return {}
    return json.loads(FIREBASE_CONFIG_PATH.read_text(encoding="utf-8"))


def is_cloud_auth_enforced() -> bool:
    """Enforce verified Firebase Auth on Cloud Run (K_SERVICE) or when CLOUD_AUTH_REQUIRED=1."""
    return bool(os.getenv("K_SERVICE")) or os.getenv("CLOUD_AUTH_REQUIRED", "").strip() == "1"


def _ensure_admin_initialized() -> Any:
    global _admin_app
    if _admin_app is not None:
        return _admin_app
    import firebase_admin  # type: ignore

    cfg = load_firebase_client_config()
    project_id = cfg.get("projectId") or os.getenv("GOOGLE_CLOUD_PROJECT")
    options = {"projectId": project_id} if project_id else {}
    try:
        _admin_app = firebase_admin.get_app()
    except ValueError:
        _admin_app = firebase_admin.initialize_app(options=options)
    return _admin_app


def get_firestore_admin_client() -> Any | None:
    """Return Firebase Admin Firestore client targeting the named database, or None locally."""
    global _firestore_db
    if _firestore_db is not None:
        return _firestore_db
    if not is_cloud_auth_enforced():
        return None
    try:
        from firebase_admin import firestore  # type: ignore

        app = _ensure_admin_initialized()
        cfg = load_firebase_client_config()
        db_id = cfg.get("firestoreDatabaseId") or "(default)"
        _firestore_db = firestore.client(app=app, database_id=db_id)
        return _firestore_db
    except Exception:
        return None


def verify_owner_request(request: Request) -> dict[str, Any]:
    """Verify Firebase ID token cryptographically via Admin SDK and confirm owner identity."""
    if not is_cloud_auth_enforced():
        return {"uid": "local", "email": ALLOWED_OWNER_EMAIL, "email_verified": True}

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in with Google to access ZoomedSecrets HQ.")
    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing Firebase ID token.")

    try:
        from firebase_admin import auth as fb_auth  # type: ignore

        _ensure_admin_initialized()
        decoded = fb_auth.verify_id_token(token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Invalid or expired sign-in session: {exc}")

    email = str(decoded.get("email", "")).lower()
    verified = bool(decoded.get("email_verified", False))
    if not verified or (ALLOWED_OWNER_EMAIL and email != ALLOWED_OWNER_EMAIL):
        raise HTTPException(
            status_code=403,
            detail="This ZoomedSecrets office is private to the channel owner.",
        )
    return decoded


def verify_optional_owner_token(token: str) -> dict[str, Any] | None:
    """Return decoded owner claims if token is a valid verified owner ID token, else None."""
    if not token:
        return None
    if not is_cloud_auth_enforced():
        return {"uid": "local", "email": ALLOWED_OWNER_EMAIL, "email_verified": True}
    try:
        from firebase_admin import auth as fb_auth  # type: ignore

        _ensure_admin_initialized()
        decoded = fb_auth.verify_id_token(token)
        email = str(decoded.get("email", "")).lower()
        verified = bool(decoded.get("email_verified", False))
        if verified and (not ALLOWED_OWNER_EMAIL or email == ALLOWED_OWNER_EMAIL):
            return decoded
    except Exception:
        return None
    return None
