import socket
import threading
import sys
from monitor import ServerMonitor

SERVERS = [
    {'id': 1, 'host': '127.0.0.1', 'port': 8001},
    {'id': 2, 'host': '127.0.0.1', 'port': 8002},
    {'id': 3, 'host': '127.0.0.1', 'port': 8003},
]

class LoadBalancer:
    def __init__(self, listen_host="127.0.0.1", listen_port=8000, algorithm="adaptive"):
        self.listen_host = listen_host
        self.listen_port = listen_port
        self.algorithm = algorithm.lower()
        self.rr_index = 0
        self.rr_lock = threading.Lock()

        # Start background health & load monitor
        self.monitor = ServerMonitor(SERVERS, check_interval=0.5)
        self.monitor.start()

    def select_server_static_rr(self):
        """Blind round robin among all servers."""
        with self.rr_lock:
            target = SERVERS[self.rr_index % len(SERVERS)]
            self.rr_index += 1
            return target

    def select_server_adaptive(self):
        """Chooses the healthiest, least loaded server based on monitor metrics."""
        stats = self.monitor.get_snapshot()

        # Filter only alive servers
        alive_servers = [s for s in SERVERS if stats[s['id']]['is_alive']]

        if not alive_servers:
            return None  # All servers are dead

        # Calculate load score for each alive server
        def calc_score(server):
            st = stats[server['id']]
            # Penalize overloaded servers heavily
            penalty = 100 if st['is_overloaded'] else 0
            score = (st['active_connections'] * 3.0) + (st['response_latency'] * 0.2) + penalty
            return score

        # Pick the server with lowest score
        best_server = min(alive_servers, key=calc_score)
        return best_server

    def forward_traffic(self, client_sock, target_server):
        try:
            backend_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            backend_sock.settimeout(2.0)
            backend_sock.connect((target_server['host'], target_server['port']))

            # Forward client -> backend
            data = client_sock.recv(1024)
            if data:
                backend_sock.sendall(data)
                # Forward backend -> client
                response = backend_sock.recv(1024)
                if response:
                    client_sock.sendall(response)
            backend_sock.close()
        except Exception as e:
            # Backend failed / timed out
            try:
                client_sock.sendall(b"ERROR: Backend failed or timed out.\n")
            except:
                pass
        finally:
            client_sock.close()

    def run(self):
        lb_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        lb_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        lb_sock.bind((self.listen_host, self.listen_port))
        lb_sock.listen(256)

        print(f"=================================================")
        print(f"[*] Load Balancer listening on {self.listen_host}:{self.listen_port}")
        print(f"[*] Mode: {self.algorithm.upper()}")
        print(f"=================================================")

        try:
            while True:
                client_sock, _ = lb_sock.accept()

                if self.algorithm == "adaptive":
                    target = self.select_server_adaptive()
                else:
                    target = self.select_server_static_rr()

                if target is None:
                    client_sock.sendall(b"ERROR: No healthy servers available.\n")
                    client_sock.close()
                    continue

                t = threading.Thread(target=self.forward_traffic, args=(client_sock, target), daemon=True)
                t.start()
        except KeyboardInterrupt:
            print("\n[!] Shutting down Load Balancer...")
        finally:
            lb_sock.close()

if __name__ == "__main__":
    algo = sys.argv[1] if len(sys.argv) > 1 else "adaptive"
    lb = LoadBalancer(algorithm=algo)
    lb.run()
