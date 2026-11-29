import socket
import time
import threading
import sys
import json

LB_HOST = "127.0.0.1"
LB_PORT = 8000

latencies = []
server_hits = {}
failed_requests = 0
lock = threading.Lock()

def send_request(req_id):
    global failed_requests
    start_time = time.time()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3.0)
        sock.connect((LB_HOST, LB_PORT))
        sock.sendall(f"GET_DATA from client {req_id}\n".encode('utf-8'))
        resp = sock.recv(1024).decode('utf-8', errors='ignore')
        sock.close()

        latency = (time.time() - start_time) * 1000  # ms

        with lock:
            if "ERROR" in resp or not resp:
                failed_requests += 1
            else:
                latencies.append(latency)
                # Parse server ID from response: "Handled by Server X ..."
                for sid in [1, 2, 3]:
                    if f"Server {sid}" in resp:
                        server_hits[sid] = server_hits.get(sid, 0) + 1
                        break
    except Exception:
        with lock:
            failed_requests += 1

def run_benchmark(total_requests=150, concurrency=15, output_file=None):
    threads = []
    start_total = time.time()

    for i in range(total_requests):
        t = threading.Thread(target=send_request, args=(i,))
        threads.append(t)
        t.start()
        # Control concurrency wave
        if len(threads) >= concurrency:
            for th in threads:
                th.join()
            threads = []

    for th in threads:
        th.join()

    total_duration = time.time() - start_total
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    throughput = (len(latencies) + failed_requests) / total_duration

    print("\n" + "="*45)
    print("           BENCHMARK RESULTS")
    print("="*45)
    print(f"Total Requests     : {total_requests}")
    print(f"Successful         : {len(latencies)}")
    print(f"Failed             : {failed_requests}")
    print(f"Average Latency    : {avg_latency:.2f} ms")
    print(f"Throughput         : {throughput:.2f} req/sec")
    print(f"Server Distribution: {dict(server_hits)}")
    print("="*45 + "\n")

    if output_file:
        result_data = {
            "total_requests": total_requests,
            "successful": len(latencies),
            "failed": failed_requests,
            "avg_latency_ms": round(avg_latency, 2),
            "throughput_rps": round(throughput, 2),
            "distribution": server_hits
        }
        with open(output_file, 'w') as f:
            json.dump(result_data, f, indent=2)

if __name__ == "__main__":
    req_count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    out_file = sys.argv[2] if len(sys.argv) > 2 else None
    run_benchmark(total_requests=req_count, concurrency=10, output_file=out_file)
