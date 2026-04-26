import socket
import threading
import os
from email.utils import formatdate

HOST = '127.0.0.1'
PORT = 8080
BASE_DIR = 'www'
LOG_FILE = 'server.log'
LOG_LOCK = threading.Lock()

def log(client_ip, method, path, status):
    with LOG_LOCK:
        with open(LOG_FILE, 'a') as f:
            f.write(f"{client_ip} | {method} {path} | {status}\n")

def is_safe_path(base_dir, requested_path):
    abs_base = os.path.abspath(base_dir)
    abs_path = os.path.abspath(os.path.join(base_dir, requested_path))
    return abs_path.startswith(abs_base)

def handle(client, addr):
    ip = addr[0]
    data = client.recv(4096).decode()
    if not data:
        client.close()
        return

    lines = data.split('\r\n')
    first = lines[0].split()

    if len(first) != 3:
        body = "<h1>400 Bad Request</h1>"
        response = "HTTP/1.1 400 Bad Request\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += "Connection: close\r\n\r\n"
        response += body
        client.send(response.encode())
        log(ip, "UNKNOWN", "UNKNOWN", "400 Bad Request")
        client.close()
        return

    method, path, version = first[0], first[1], first[2]

    if method not in ['GET', 'HEAD']:
        body = "<h1>400 Bad Request</h1>"
        response = "HTTP/1.1 400 Bad Request\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += "Connection: close\r\n\r\n"
        response += body
        client.send(response.encode())
        log(ip, method, path, "400 Bad Request")
        client.close()
        return

    if path == '/':
        path = '/index.html'

    if not is_safe_path(BASE_DIR, path[1:]):
        body = "<h1>403 Forbidden</h1>"
        response = "HTTP/1.1 403 Forbidden\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += "Connection: close\r\n\r\n"
        response += body
        client.send(response.encode())
        log(ip, method, path, "403 Forbidden")
        client.close()
        return

    file_path = os.path.join(BASE_DIR, path[1:])
    if not os.path.exists(file_path):
        body = "<h1>404 Not Found</h1>"
        response = "HTTP/1.1 404 Not Found\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += "Connection: close\r\n\r\n"
        response += body
        client.send(response.encode())
        log(ip, method, path, "404 Not Found")
        client.close()
        return

    with open(file_path, 'rb') as f:
        body = f.read()

    if file_path.endswith('.html'):
        ct = 'text/html'
    elif file_path.endswith('.jpg') or file_path.endswith('.jpeg'):
        ct = 'image/jpeg'
    else:
        ct = 'text/plain'

    mtime = os.path.getmtime(file_path)
    last_mod = formatdate(mtime, usegmt=True)

    if_modified = None
    for line in lines:
        if line.startswith('If-Modified-Since:'):
            if_modified = line.split(':', 1)[1].strip()

    if if_modified and if_modified == last_mod:
        response = "HTTP/1.1 304 Not Modified\r\n\r\n"
        client.send(response.encode())
        log(ip, method, path, "304 Not Modified")
        client.close()
        return

    if method == 'GET':
        response = "HTTP/1.1 200 OK\r\n"
        response += f"Content-Type: {ct}\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += f"Last-Modified: {last_mod}\r\n"
        response += "Connection: close\r\n\r\n"
        client.send(response.encode())
        client.send(body)
        log(ip, method, path, "200 OK")
    elif method == 'HEAD':
        response = "HTTP/1.1 200 OK\r\n"
        response += f"Content-Type: {ct}\r\n"
        response += f"Content-Length: {len(body)}\r\n"
        response += f"Last-Modified: {last_mod}\r\n"
        response += "Connection: close\r\n\r\n"
        client.send(response.encode())
        log(ip, method, path, "200 OK")

    client.close()

def start():
    if not os.path.exists(BASE_DIR):
        os.makedirs(BASE_DIR)
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(5)
    print(f"Server running at http://{HOST}:{PORT}")
    print("To stop: close this terminal window")

    while True:
        client, addr = s.accept()
        t = threading.Thread(target=handle, args=(client, addr))
        t.start()

if __name__ == '__main__':
    start()
