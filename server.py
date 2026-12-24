
# server.py
import socket
import socketserver
import threading
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from net import HOST, TCP_PORT, UDP_PORT, send_json, recv_json

DATABASE = Path(__file__).with_name("vehicles.db")


def get_db():
    conn = sqlite3.connect(DATABASE, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    conn = get_db()
    # WAL: web đọc dữ liệu trong khi server đang ghi mà không bị khóa
    conn.execute("PRAGMA journal_mode=WAL")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            car_id TEXT PRIMARY KEY,
            name TEXT,
            brand TEXT,
            speed REAL,
            temperature REAL,
            fuel REAL,
            tire_pressure REAL,
            updated_at TEXT
        )
    """)

    # Bổ sung cột nếu database cũ chưa có
    columns = [
        row["name"] for row in
        conn.execute("PRAGMA table_info(vehicles)").fetchall()
    ]

    for column, data_type in [
        ("name", "TEXT"),
        ("brand", "TEXT"),
        ("updated_at", "TEXT")
    ]:
        if column not in columns:
            conn.execute(
                f"ALTER TABLE vehicles ADD COLUMN {column} {data_type}"
            )

    conn.execute("""
        CREATE TABLE IF NOT EXISTS maintenance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            car_id TEXT,
            message TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def udp_server(udp):
    conn = get_db()  # dùng một kết nối cho cả luồng UDP

    while True:
        try:
            raw_data, _ = udp.recvfrom(4096)
            v = json.loads(raw_data.decode("utf-8"))

            with conn:
                conn.execute("""
                    INSERT OR REPLACE INTO vehicles
                    (car_id, name, brand, speed, temperature,
                     fuel, tire_pressure, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    v["car_id"], v["name"], v["brand"], v["speed"],
                    v["temperature"], v["fuel"], v["tire_pressure"],
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))

        except Exception as error:
            print("[UDP] Lỗi:", error)


def process_tcp_request(request):
    action = request.get("action")

    if action == "maintenance":
        car_id = request.get("car_id", "")
        message = request.get("message", "Yêu cầu bảo dưỡng")

        conn = get_db()
        conn.execute("""
            INSERT INTO maintenance (car_id, message, created_at)
            VALUES (?, ?, ?)
        """, (
            car_id,
            message,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()
        conn.close()

        return {
            "status": "success",
            "message": f"Đã tiếp nhận yêu cầu bảo dưỡng xe {car_id}"
        }

    if action == "rpc":
        distance = float(request.get("distance", 100))

        if not 0 < distance <= 10000:
            return {
                "status": "error",
                "message": "Quãng đường phải lớn hơn 0 và không quá 10000 km"
            }

        conn = get_db()
        row = conn.execute("""
            SELECT AVG(speed) AS average_speed
            FROM vehicles
            WHERE speed > 0
        """).fetchone()
        conn.close()

        average_speed = row["average_speed"] or 0

        if average_speed <= 0:
            return {
                "status": "error",
                "message": "Chưa có dữ liệu tốc độ từ các xe"
            }

        # Mô hình giả lập mức tiêu thụ 8 lít / 100 km
        fuel_consumption = distance * 8 / 100
        travel_time = distance / average_speed

        return {
            "status": "success",
            "average_speed": round(average_speed, 2),
            "fuel_consumption": round(fuel_consumption, 2),
            "travel_time": round(travel_time, 2),
            "distance": distance
        }

    return {
        "status": "error",
        "message": "Hành động không hợp lệ"
    }


class TCPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(5)  # client im lặng không giữ kết nối mãi
        try:
            response = process_tcp_request(recv_json(self.request))
        except Exception as error:
            print("[TCP] Lỗi:", error)
            response = {"status": "error", "message": "Yêu cầu không hợp lệ"}
        try:
            send_json(self.request, response)
        except OSError:
            pass


class TCPServer(socketserver.ThreadingTCPServer):
    daemon_threads = True  # mỗi client một luồng
    # Trên Windows, SO_REUSEADDR cho phép 2 server cùng cổng nên chỉ bật ở OS khác
    allow_reuse_address = os.name != "nt"


if __name__ == "__main__":
    init_database()

    # Mở cổng ở luồng chính để báo lỗi ngay nếu cổng đang bị dùng
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind((HOST, UDP_PORT))

    with TCPServer((HOST, TCP_PORT), TCPHandler) as tcp:
        threading.Thread(target=udp_server, args=(udp,), daemon=True).start()
        print(f"CAR MONITORING SERVER - TCP {TCP_PORT}, UDP {UDP_PORT} (Ctrl+C để dừng)")
        try:
            tcp.serve_forever()
        except KeyboardInterrupt:
            print("Đã dừng server.")
