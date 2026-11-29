import socket
import time
import threading

class ServerMonitor:
    def __init__(self, server_list, check_interval=1.0):
        # server_list format: [{'id': 1, 'host': '127.0.0.1', 'port': 8001}, ...]
        self.servers = server_list
        self.check_interval = check_interval
        self.status = {}
        self.lock = threading.Lock()
        self.is_running = True

        for s in self.servers:
            self.status[s['id']] = {
                'host': s['host'],
                'port': s['port'],
                'is_alive': False,
                'active_connections': 0,
                'cpu_load': 0.0,
                'response_latency': 999.0,
                'is_overloaded': False
            }

    def probe_server(self, server):
        sid = server['id']
        host = server['host']
        port = server['port']
        start_time = time.time()

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)  # 500ms timeout for health check
            sock.connect((host, port))
            sock.sendall(b"HEALTH_CHECK\n")
            raw_data = sock.recv(1024).decode('utf-8').strip()
            latency = (time.time() - start_time) * 1000  # in ms
            sock.close()

            # Parse "OK|active_connections|cpu"
            parts = raw_data.split('|')
            if len(parts) >= 3 and parts[0] == "OK":
                active_conn = int(parts[1])
                cpu = float(parts[2])
                overloaded = (active_conn > 15) or (cpu > 85.0)

                with self.lock:
                    self.status[sid]['is_alive'] = True
                    self.status[sid]['active_connections'] = active_conn
                    self.status[sid]['cpu_load'] = cpu
                    self.status[sid]['response_latency'] = latency
                    self.status[sid]['is_overloaded'] = overloaded
                return

        except Exception:
            pass

        # Mark dead on failure
        with self.lock:
            self.status[sid]['is_alive'] = False
            self.status[sid]['active_connections'] = 9999
            self.status[sid]['response_latency'] = 9999.0
            self.status[sid]['is_overloaded'] = False

    def monitor_loop(self):
        while self.is_running:
            threads = []
            for s in self.servers:
                t = threading.Thread(target=self.probe_server, args=(s,))
                t.start()
                threads.append(t)
            for t in threads:
                t.join()
            time.sleep(self.check_interval)

    def start(self):
        t = threading.Thread(target=self.monitor_loop, daemon=True)
        t.start()

    def get_snapshot(self):
        with self.lock:
            return {k: dict(v) for k, v in self.status.items()}
