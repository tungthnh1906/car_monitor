# net.py - Giao thức TCP: mỗi tin nhắn là một dòng JSON
import json
import socket

HOST = "127.0.0.1"
TCP_PORT = 5001
UDP_PORT = 5002


def send_json(sock, data):
    sock.sendall((json.dumps(data) + "\n").encode("utf-8"))


def recv_json(sock):
    # recv() có thể trả về từng phần, nên đọc đến khi gặp ký tự xuống dòng
    with sock.makefile("rb") as f:
        line = f.readline(65536)
    if not line.endswith(b"\n"):
        raise ConnectionError("Tin nhắn không đầy đủ")
    data = json.loads(line)
    if not isinstance(data, dict):
        raise ValueError("Dữ liệu phải là đối tượng JSON")
    return data


def request(data):
    with socket.create_connection((HOST, TCP_PORT), timeout=3) as sock:
        send_json(sock, data)
        return recv_json(sock)
