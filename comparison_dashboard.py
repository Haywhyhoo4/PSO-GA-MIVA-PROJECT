import os
from html import escape

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from mininet_sdn_simulator import MininetTopologySimulator
from sdn_optimizer import EnterpriseNetwork, HybridOptimizer, calculate_fitness


OUTPUT_DIR = 'comparison_output'


def collect_pso_ga_result():
    network = EnterpriseNetwork()
    optimizer = HybridOptimizer(network)
    promising_regions = optimizer.evolve_population_ga()
    optimal_path, fitness, stats = optimizer.local_search_pso(promising_regions)

    return {
        'model': 'PSO-GA Optimizer',
        'best_path': optimal_path,
        'fitness_score': fitness,
        'avg_latency': round(stats['latency'], 2),
        'avg_packet_loss': round(stats['packet_loss'] * 100, 4),
        'execution_time_ms': None,
    }


def collect_mininet_summary():
    simulator = MininetTopologySimulator()
    records = simulator.run_trials(trials=200)
    summary = simulator.summarize(records)

    best_path, best_stats = min(
        summary.items(),
        key=lambda item: (item[1]['avg_latency'], item[1]['avg_packet_loss'])
    )

    return {
        'model': 'Mininet-style Simulation',
        'best_path': list(best_path),
        'fitness_score': None,
        'avg_latency': best_stats['avg_latency'],
        'avg_packet_loss': round(best_stats['avg_packet_loss'] * 100, 4),
        'execution_time_ms': None,
    }


def save_dashboard(pso_ga, mininet):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    labels = ['Latency (ms)', 'Packet Loss (%)']
    values = [
        [pso_ga['avg_latency'], mininet['avg_latency']],
        [pso_ga['avg_packet_loss'], mininet['avg_packet_loss']],
    ]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    x = range(2)
    for ax, title, series in zip(axes, labels, values):
        ax.bar(x, series, color=['#2563eb', '#ef4444'])
        ax.set_title(title)
        ax.set_xticks(list(x))
        ax.set_xticklabels(['PSO-GA', 'Mininet'])
        ax.set_ylabel(title)
        ax.grid(axis='y', linestyle='--', alpha=0.4)

    fig.suptitle('PSO-GA vs Mininet-style SDN Route Comparison')
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'comparison_dashboard.png'))
    plt.close(fig)

    html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8">
      <title>PSO-GA vs Mininet Comparison Dashboard</title>
      <style>
        body {{ font-family: Arial, sans-serif; margin: 24px; background: #f8fafc; }}
        .wrap {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }}
        .card {{ background: white; border-radius: 10px; padding: 18px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
        h2 {{ margin-top: 0; }}
        ul {{ padding-left: 18px; }}
        img {{ width: 100%; border-radius: 8px; }}
      </style>
    </head>
    <body>
      <h1>PSO-GA vs Mininet-style SDN Comparison Dashboard</h1>
      <div class="wrap">
        <div class="card">
          <h2>{escape(pso_ga['model'])}</h2>
          <p><strong>Best Path:</strong> {escape(' -> '.join(map(str, pso_ga['best_path'])))} </p>
          <p><strong>Fitness Score:</strong> {pso_ga['fitness_score']}</p>
          <p><strong>Average Latency:</strong> {pso_ga['avg_latency']} ms</p>
          <p><strong>Average Packet Loss:</strong> {pso_ga['avg_packet_loss']}%</p>
        </div>
        <div class="card">
          <h2>{escape(mininet['model'])}</h2>
          <p><strong>Best Path:</strong> {escape(' -> '.join(map(str, mininet['best_path'])))} </p>
          <p><strong>Fitness Score:</strong> {mininet['fitness_score']}</p>
          <p><strong>Average Latency:</strong> {mininet['avg_latency']} ms</p>
          <p><strong>Average Packet Loss:</strong> {mininet['avg_packet_loss']}%</p>
        </div>
      </div>
      <div class="card" style="margin-top: 24px;">
        <h2>Side-by-Side Comparison Chart</h2>
        <img src="comparison_dashboard.png" alt="Comparison Chart">
      </div>
    </body>
    </html>
    """

    with open(os.path.join(OUTPUT_DIR, 'index.html'), 'w', encoding='utf-8') as handle:
        handle.write(html)


def main():
    pso_ga = collect_pso_ga_result()
    mininet = collect_mininet_summary()
    save_dashboard(pso_ga, mininet)

    print('Comparison dashboard generated successfully.')
    print('Artifacts:')
    print(f" - {os.path.join(OUTPUT_DIR, 'comparison_dashboard.png')}")
    print(f" - {os.path.join(OUTPUT_DIR, 'index.html')}")


if __name__ == '__main__':
    main()
