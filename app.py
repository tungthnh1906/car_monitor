
# app.py
from flask import Flask, render_template, jsonify, request
import sqlite3
import net
from datetime import datetime
from pathlib import Path

app = Flask(__name__)
DATABASE = Path(__file__).with_name("vehicles.db")


def get_db():
    conn = sqlite3.connect(DATABASE, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/vehicles")
def get_vehicles():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM vehicles ORDER BY car_id"
    ).fetchall()
    conn.close()

    # Tính trạng thái ONLINE ở server, không phụ thuộc giờ của trình duyệt
    now = datetime.now()
    vehicles = []
    for row in rows:
        car = dict(row)
        try:
            updated = datetime.strptime(car["updated_at"], "%Y-%m-%d %H:%M:%S")
            car["online"] = (now - updated).total_seconds() < 5
        except (TypeError, ValueError):
            car["online"] = False
        vehicles.append(car)

    return jsonify(vehicles)


@app.route("/api/maintenance", methods=["GET", "POST"])
def maintenance():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}

        if not data.get("car_id"):
            return jsonify({
                "status": "error",
                "message": "Thiếu mã xe"
            }), 400

        try:
            result = net.request({
                "action": "maintenance",
                "car_id": data["car_id"],
                "message": data.get(
                    "message", "Yêu cầu bảo dưỡng"
                )
            })
            return jsonify(result)

        except (OSError, ValueError):
            return jsonify({
                "status": "error",
                "message": "Không kết nối được Server TCP"
            }), 503

    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM maintenance
        ORDER BY id DESC LIMIT 20
    """).fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])


@app.route("/api/rpc", methods=["POST"])
def rpc():
    data = request.get_json(silent=True) or {}

    try:
        distance = float(data.get("distance", 100))

        result = net.request({
            "action": "rpc",
            "distance": distance
        })

        status_code = 200 if result.get("status") == "success" else 400
        return jsonify(result), status_code

    except (TypeError, ValueError, OSError):
        return jsonify({
            "status": "error",
            "message": "Không thể thực hiện RPC. Hãy kiểm tra Server."
        }), 503


if __name__ == "__main__":
    print("CAR MONITORING WEB")
    app.run(
        host="127.0.0.1",
        port=5000,
        threaded=True
    )
