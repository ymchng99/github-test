import re
import socket
import webbrowser
from datetime import datetime
from pathlib import Path
from threading import Timer

from flask import (
    Flask,
    abort,
    jsonify,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

import database as db
import excel_writer

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_STORE_DIR = BASE_DIR / "templates_store"
GENERATED_DIR = BASE_DIR / "generated"

app = Flask(__name__)


def _safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# ---------- pages ----------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/new")
def new_request_page():
    templates = db.list_templates()
    groups = db.list_groups()
    return render_template("new_request.html", templates=templates, groups=groups)


@app.route("/history")
def history_page():
    groups = db.list_groups()
    return render_template("history.html", groups=groups)


@app.route("/templates-manage")
def manage_templates_page():
    templates = db.list_templates()
    return render_template("manage_templates.html", templates=templates)


# ---------- template APIs ----------

@app.route("/api/templates", methods=["GET"])
def api_list_templates():
    rows = db.list_templates()
    return jsonify(
        [
            {
                "id": r["id"],
                "name": r["name"],
                "is_default": bool(r["is_default"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    )


@app.route("/api/templates", methods=["POST"])
def api_add_template():
    file = request.files.get("file")
    if file is None or file.filename == "":
        return jsonify(error="파일을 선택해주세요."), 400
    if not file.filename.lower().endswith(".xlsx"):
        return jsonify(error="xlsx 파일만 업로드할 수 있습니다."), 400

    name = (request.form.get("name") or "").strip() or file.filename
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    safe_name = secure_filename(file.filename) or "template.xlsx"
    stored_filename = f"{timestamp}_{safe_name}"
    file.save(TEMPLATES_STORE_DIR / stored_filename)

    template_id = db.add_template(name, stored_filename)
    return jsonify(id=template_id, name=name)


@app.route("/api/templates/<int:template_id>", methods=["DELETE"])
def api_delete_template(template_id):
    template = db.get_template(template_id)
    ok, err = db.delete_template(template_id)
    if not ok:
        return jsonify(error=err), 400
    if template is not None:
        file_path = TEMPLATES_STORE_DIR / template["filename"]
        if file_path.exists():
            file_path.unlink()
    return jsonify(success=True)


# ---------- group APIs ----------

@app.route("/api/groups", methods=["GET"])
def api_list_groups():
    rows = db.list_groups()
    return jsonify([{"id": r["id"], "name": r["name"]} for r in rows])


@app.route("/api/groups", methods=["POST"])
def api_add_group():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify(error="조 이름을 입력해주세요."), 400
    group_id = db.get_or_create_group(name)
    return jsonify(id=group_id, name=name)


@app.route("/api/groups/<int:group_id>/requests", methods=["GET"])
def api_group_requests(group_id):
    group = db.get_group(group_id)
    if group is None:
        return jsonify(error="존재하지 않는 조입니다."), 404
    rows = db.list_requests_by_group(group_id)
    result = []
    for r in rows:
        items = db.get_request_items(r["id"])
        result.append(
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "total_amount": r["total_amount"],
                "item_count": len(items),
                "item_summary": ", ".join(i["name"] for i in items[:3])
                + ("..." if len(items) > 3 else ""),
            }
        )
    return jsonify(result)


# ---------- request APIs ----------

@app.route("/api/requests", methods=["POST"])
def api_create_request():
    data = request.get_json(silent=True) or {}
    group_name = (data.get("group_name") or "").strip()
    items_in = data.get("items") or []

    if not group_name:
        return jsonify(error="조 이름을 입력해주세요."), 400

    try:
        template_id = int(data.get("template_id"))
    except (TypeError, ValueError):
        return jsonify(error="양식을 선택해주세요."), 400

    template = db.get_template(template_id)
    if template is None:
        return jsonify(error="존재하지 않는 양식입니다."), 400

    items = []
    for it in items_in:
        name = (it.get("name") or "").strip()
        if not name:
            continue
        items.append(
            {
                "name": name,
                "spec": (it.get("spec") or "").strip(),
                "qty": max(_safe_int(it.get("qty"), 0), 0),
                "unit_price": max(_safe_int(it.get("unit_price"), 0), 0),
                "link": (it.get("link") or "").strip(),
                "note": (it.get("note") or "").strip(),
            }
        )

    if not items:
        return jsonify(error="품목을 1개 이상 입력해주세요."), 400

    group_id = db.get_or_create_group(group_name)
    template_path = TEMPLATES_STORE_DIR / template["filename"]

    out_filename, total_amount = excel_writer.generate_request_excel(
        template_path, group_name, items, group_id, template_id
    )

    request_id = db.create_request(group_id, template_id, out_filename, total_amount, items)

    return jsonify(
        request_id=request_id,
        total_amount=total_amount,
        download_url=url_for("download_request", request_id=request_id),
    )


@app.route("/api/requests/<int:request_id>", methods=["GET"])
def api_request_detail(request_id):
    req = db.get_request(request_id)
    if req is None:
        return jsonify(error="존재하지 않는 요청서입니다."), 404
    group = db.get_group(req["group_id"])
    items = db.get_request_items(request_id)
    return jsonify(
        {
            "id": req["id"],
            "group_name": group["name"] if group else "",
            "created_at": req["created_at"],
            "total_amount": req["total_amount"],
            "items": [
                {
                    "seq": i["seq"],
                    "name": i["name"],
                    "spec": i["spec"],
                    "qty": i["qty"],
                    "unit_price": i["unit_price"],
                    "amount": i["amount"],
                    "link": i["link"],
                    "note": i["note"],
                }
                for i in items
            ],
        }
    )


_SAFE_NAME_RE = re.compile(r"[\\/:*?\"<>|]")


@app.route("/requests/<int:request_id>/download")
def download_request(request_id):
    req = db.get_request(request_id)
    if req is None:
        abort(404)
    group = db.get_group(req["group_id"])
    group_name = _SAFE_NAME_RE.sub("_", group["name"] if group else "조")
    date_str = req["created_at"][:10].replace("-", "")
    download_name = f"구매요청서_{group_name}_{date_str}.xlsx"
    return send_from_directory(
        GENERATED_DIR, req["filename"], as_attachment=True, download_name=download_name
    )


def _open_browser():
    webbrowser.open("http://127.0.0.1:5000")


def _local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    db.init_db()
    Timer(1.0, _open_browser).start()
    print("=" * 50)
    print("이 PC에서 접속:            http://127.0.0.1:5000")
    print(f"같은 와이파이의 다른 기기: http://{_local_ip()}:5000")
    print("(다른 기기 접속이 안 되면 Windows 방화벽에서")
    print(" '개인 네트워크' 접근을 허용해주세요)")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=False)
