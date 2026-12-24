
# client.py
import socket
import json
import net
import time
import random
import threading

from net import HOST, UDP_PORT

CARS = [
    {
        "car_id": "CAR001",
        "name": "Ferrari 488 GTB",
        "brand": "Ferrari",
        "speed": 80,
        "temperature": 85,
        "fuel": 90,
        "tire_pressure": 32.0
    },
    {
        "car_id": "CAR002",
        "name": "Lamborghini Huracan",
        "brand": "Lamborghini",
        "speed": 100,
        "temperature": 90,
        "fuel": 85,
        "tire_pressure": 33.0
    },
    {
        "car_id": "CAR003",
        "name": "Mercedes-AMG GT",
        "brand": "Mercedes",
        "speed": 70,
        "temperature": 82,
        "fuel": 95,
        "tire_pressure": 31.5
    },
    {
        "car_id": "CAR004",
        "name": "Porsche 911",
        "brand": "Porsche",
        "speed": 90,
        "temperature": 88,
        "fuel": 80,
        "tire_pressure": 32.5
    }
]


def send_sensor_data(car):
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    while True:
        car["speed"] = max(
            0, min(220, car["speed"] + random.randint(-3, 3))
        )

        car["temperature"] = max(
            70, min(120, car["temperature"] + random.uniform(-0.4, 0.4))
        )

        car["fuel"] = max(
            0, car["fuel"] - random.uniform(0.001, 0.02)
        )

        car["tire_pressure"] = max(
            25, min(
                38,
                car["tire_pressure"] + random.uniform(-0.1, 0.1)
            )
        )

        data = {
            "car_id": car["car_id"],
            "name": car["name"],
            "brand": car["brand"],
            "speed": car["speed"],
            "temperature": round(car["temperature"], 1),
            "fuel": round(car["fuel"], 2),
            "tire_pressure": round(car["tire_pressure"], 1)
        }

        try:
            udp.sendto(
                json.dumps(data).encode("utf-8"),
                (HOST, UDP_PORT)
            )
        except OSError as error:
            print("[UDP] Lỗi gửi dữ liệu:", error)

        time.sleep(1)


def send_maintenance(car):
    request = {
        "action": "maintenance",
        "car_id": car["car_id"],
        "message": f"Yêu cầu bảo dưỡng xe {car['name']}"
    }

    try:
        response = net.request(request)
        print("\n[TCP] Phản hồi:", response.get("message"))

    except (OSError, ValueError) as error:
        print("[TCP] Không thể kết nối Server:", error)


if __name__ == "__main__":
    print("CAR MONITORING - 4 XE ĐANG KHỞI ĐỘNG")

    for car in CARS:
        threading.Thread(
            target=send_sensor_data,
            args=(car,),
            daemon=True
        ).start()

    while True:
        print("\nChọn xe gửi yêu cầu bảo dưỡng:")
        for index, car in enumerate(CARS, start=1):
            print(f"{index}. {car['name']}")

        print("0. Thoát")

        try:
            choice = int(input("Lựa chọn: "))

            if choice == 0:
                break

            if 1 <= choice <= len(CARS):
                send_maintenance(CARS[choice - 1])
            else:
                print("Lựa chọn không hợp lệ.")

        except (KeyboardInterrupt, EOFError):
            break
        except ValueError:
            print("Vui lòng nhập số.")
