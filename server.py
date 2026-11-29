import socket
import threading
import time
import sys
import psutil

class TCPServer:
    def __init__(self, host="127.0.0.1", port=8001, server_id=1, base_delay=0.05):
        self.host = host
        self.port = port
        self.server_id = server_id
        self.base_delay = base_delay  # Simulated processing time (seconds)
        self.active_connections = 0
        self.total_requests = 0
        self.is_running = True
        self.lock = threading.Lock()

    def handle_client(self, client_socket):
        with self.lock:
            self.active_connections += 1
            self.total_requests += 1

        try:
            data = client_socket.recv(1024).decode('utf-8', errors='ignore').strip()

            # Health & Load probing protocol used by the Monitor
            if data == "HEALTH_CHECK":
                # Returns: STATUS|ACTIVE_CONNECTIONS|CPU_PERCENT
                cpu = psutil.cpu_percent(interval=None)
                response = f"OK|{self.active_connections - 1}|{cpu:.1f}\n"
                client_socket.sendall(response.encode('utf-8'))
                return

            # Simulate backend processing time based on load
            # More active connections = slightly slower response (realistic behavior)
            delay = self.base_delay + (self.active_connections * 0.02)
            time.sleep(delay)

            response = f"Handled by Server {self.server_id} (Port {self.port}) | Load: {self.active_connections} active\n"
            client_socket.sendall(response.encode('utf-8'))

        except Exception as e:
            pass
        finally:
            with self.lock:
                self.active_connections -= 1
            client_socket.close()

    def start(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((self.host, self.port))
        server_sock.listen(128)
        print(f"[*] Server {self.server_id} running on {self.host}:{self.port} (Base delay: {self.base_delay}s)")

        try:
            while self.is_running:
                client_sock, _ = server_sock.accept()
                t = threading.Thread(target=self.handle_client, args=(client_sock,), daemon=True)
                t.start()
        except KeyboardInterrupt:
            print(f"\n[!] Shutting down Server {self.server_id}...")
        finally:
            server_sock.close()

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 server.py <port> <server_id> [base_delay_seconds]")
        sys.exit(1)

    port = int(sys.argv[1])
    sid = int(sys.argv[2])
    delay = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05

    server = TCPServer(port=port, server_id=sid, base_delay=delay)
    server.start()
