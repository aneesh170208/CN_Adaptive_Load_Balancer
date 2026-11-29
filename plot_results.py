import json
import matplotlib.pyplot as plt
import os

def generate_comparison_chart(static_json="static.json", adaptive_json="adaptive.json"):
    if not os.path.exists(static_json) or not os.path.exists(adaptive_json):
        print("[!] Please run benchmarks first to generate static.json and adaptive.json!")
        return

    with open(static_json) as f:
        static_data = json.load(f)
    with open(adaptive_json) as f:
        adaptive_data = json.load(f)

    labels = ['Avg Latency (ms)', 'Throughput (req/s)', 'Failed Requests']
    static_vals = [static_data['avg_latency_ms'], static_data['throughput_rps'], static_data['failed']]
    adaptive_vals = [adaptive_data['avg_latency_ms'], adaptive_data['throughput_rps'], adaptive_data['failed']]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    # Bar chart: Latency and Throughput
    x = range(len(labels))
    width = 0.35
    axes[0].bar([i - width/2 for i in x], static_vals, width=width, label='Static (Round Robin)', color='#e74c3c')
    axes[0].bar([i + width/2 for i in x], adaptive_vals, width=width, label='Adaptive (Load-Aware)', color='#2ecc71')
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_title('Performance Comparison')
    axes[0].set_ylabel('Metric Values')
    axes[0].legend()
    axes[0].grid(axis='y', linestyle='--', alpha=0.6)

    # Server distribution comparison
    servers = ['Server 1 (Busy)', 'Server 2 (Normal)', 'Server 3 (Normal)']
    s_dist = [static_data['distribution'].get(str(i), 0) for i in [1, 2, 3]]
    a_dist = [adaptive_data['distribution'].get(str(i), 0) for i in [1, 2, 3]]

    xs = range(3)
    axes[1].bar([i - width/2 for i in xs], s_dist, width=width, label='Static (Blind)', color='#e74c3c')
    axes[1].bar([i + width/2 for i in xs], a_dist, width=width, label='Adaptive (Smart)', color='#2ecc71')
    axes[1].set_xticks(xs)
    axes[1].set_xticklabels(servers)
    axes[1].set_title('Request Distribution (Server 1 was slow/busy)')
    axes[1].set_ylabel('Requests Handled')
    axes[1].legend()
    axes[1].grid(axis='y', linestyle='--', alpha=0.6)

    plt.tight_layout()
    plt.savefig('comparison_result.png', dpi=300)
    print("[+] Graph saved successfully as 'comparison_result.png'!")

if __name__ == "__main__":
    generate_comparison_chart()
