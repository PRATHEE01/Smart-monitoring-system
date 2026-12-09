"""backend/code_explorer_routes.py

Lets the running application show its OWN source tree and file contents
(for the in-app Source Code Explorer page), and ship the whole project as
a downloadable ZIP. Access is strictly confined to the project directory —
every path is resolved and checked against PROJECT_ROOT before any file
is touched, so this cannot be used to read or export arbitrary files on
the host.
"""

import os
import zipfile
import io

from flask import Blueprint, jsonify, request, send_file, abort

code_bp = Blueprint("code_explorer", __name__, url_prefix="/api")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

EXCLUDE_DIRS = {"__pycache__", ".git", "node_modules", ".pytest_cache"}
EXCLUDE_FILES = {"energy_monitor.db"}

TEXT_EXTENSIONS = {".py", ".html", ".css", ".js", ".sql", ".md", ".txt", ".cfg", ".ini"}


def _safe_join(rel_path):
    """Resolve rel_path under PROJECT_ROOT and refuse any traversal outside it."""
    full = os.path.abspath(os.path.join(PROJECT_ROOT, rel_path))
    if not full.startswith(PROJECT_ROOT):
        abort(400, "Invalid path.")
    return full


def _build_tree(path):
    name = os.path.basename(path) or os.path.basename(PROJECT_ROOT)
    rel = os.path.relpath(path, PROJECT_ROOT).replace("\\", "/")
    if os.path.isdir(path):
        children = []
        try:
            entries = sorted(os.listdir(path))
        except OSError:
            entries = []
        for entry in entries:
            if entry in EXCLUDE_DIRS or entry in EXCLUDE_FILES:
                continue
            children.append(_build_tree(os.path.join(path, entry)))
        return {"type": "folder", "name": name, "path": rel, "children": children}
    return {"type": "file", "name": name, "path": rel, "size": os.path.getsize(path)}


@code_bp.get("/source/tree")
def source_tree():
    return jsonify(_build_tree(PROJECT_ROOT))


@code_bp.get("/source/file")
def source_file():
    rel_path = request.args.get("path", "")
    full = _safe_join(rel_path)
    if not os.path.isfile(full):
        return jsonify({"error": "File not found."}), 404
    ext = os.path.splitext(full)[1]
    if ext not in TEXT_EXTENSIONS:
        return jsonify({"error": "Binary or unsupported file type."}), 415
    with open(full, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    return jsonify({"path": rel_path, "extension": ext, "content": content})


@code_bp.get("/project/export")
def export_project():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(PROJECT_ROOT):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
            for fname in files:
                if fname in EXCLUDE_FILES:
                    continue
                full = os.path.join(root, fname)
                arcname = os.path.join(
                    "smart-energy-monitoring",
                    os.path.relpath(full, PROJECT_ROOT),
                )
                zf.write(full, arcname)
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="smart-energy-monitoring.zip",
    )
