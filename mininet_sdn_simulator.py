import os
import random
import statistics
import time
from collections import defaultdict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


class MininetTopologySimulator:
    def __init__(self):
        self.hosts = ['h1', 'h2', 'h3', 'h4']
        self.switches = ['s1', 's2', 's3']
        self.paths = [
            ['h1', 's1', 's2', 'h2'],
            ['h1', 's1', 's3', 'h3'],
            ['h1', 's1', 's2', 's3', 'h4'],
            ['h1', 's2', 's3', 'h4'],
        ]

    def sample_path_metrics(self, path):
        """
        A Mininet-like simulation of route health across repeated trials.
        Paths involving s2 or h2 are given slightly worse link behavior
        to emulate a stressed enterprise route.
        """
        if 'h2' in path or 's2' in path:
            latency = random.uniform(90, 180)
            packet_loss = random.uniform(0.04, 0.12)
        else:
            latency = random.uniform(12, 35)
            packet_loss = random.uniform(0.00, 0.02)

        return {
            'latency': latency,
            'packet_loss': packet_loss,
        }

    def run_trials(self, trials=200):
        records = []
        for trial in range(trials):
            for path in self.paths:
                metrics = self.sample_path_metrics(path)
                records.append({
                    'trial': trial,
                    'path': tuple(path),
                    'latency': metrics['latency'],
                    'packet_loss': metrics['packet_loss'],
                })
        return records

    def summarize(self, records):
        by_path = defaultdict(list)
        for row in records:
            by_path[row['path']].append(row)

        summary = {}
        for path, rows in by_path.items():
            latencies = [row['latency'] for row in rows]
            losses = [row['packet_loss'] for row in rows]

            summary[path] = {
                'avg_latency': round(statistics.mean(latencies), 2),
                'median_latency': round(statistics.median(latencies), 2),
                'std_latency': round(statistics.pstdev(latencies), 2),
                'avg_packet_loss': round(statistics.mean(losses), 4),
                'max_packet_loss': round(max(losses), 4),
                'count': len(rows),
            }

        return summary

    def plot_results(self, summary, output_dir='simulation_output'):
        os.makedirs(output_dir, exist_ok=True)

        labels = [" -> ".join(path) for path in summary.keys()]
        avg_latency = [summary[path]['avg_latency'] for path in summary.keys()]
        avg_loss = [summary[path]['avg_packet_loss'] * 100 for path in summary.keys()]

        plt.figure(figsize=(10, 5))
        plt.bar(labels, avg_latency, color='#3b82f6')
        plt.ylabel('Average Latency (ms)')
        plt.title('Average Latency by Path')
        plt.xticks(rotation=20, ha='right')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'avg_latency_by_path.png'))
        plt.close()

        plt.figure(figsize=(10, 5))
        plt.bar(labels, avg_loss, color='#ef4444')
        plt.ylabel('Average Packet Loss (%)')
        plt.title('Average Packet Loss by Path')
        plt.xticks(rotation=20, ha='right')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'avg_packet_loss_by_path.png'))
        plt.close()

        plt.figure(figsize=(8, 8))
        plt.pie(
            avg_latency,
            labels=labels,
            autopct='%1.1f%%',
            startangle=90,
            explode=[0.05 for _ in labels],
        )
        plt.title('Latency Share Across Simulated Paths')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'latency_share_pie.png'))
        plt.close()

        return [
            os.path.join(output_dir, 'avg_latency_by_path.png'),
            os.path.join(output_dir, 'avg_packet_loss_by_path.png'),
            os.path.join(output_dir, 'latency_share_pie.png'),
        ]


def main():
    print('Initializing Mininet-style SDN path simulator...')
    simulator = MininetTopologySimulator()

    start = time.time()
    records = simulator.run_trials(trials=200)
    summary = simulator.summarize(records)
    execution_time = round((time.time() - start) * 1000, 2)

    print('\nStatistical Summary (200 simulation trials)')
    print('=' * 80)
    for path, values in summary.items():
        print(f'Path: {" -> ".join(path)}')
        print(f"  Avg Latency: {values['avg_latency']} ms")
        print(f"  Median Latency: {values['median_latency']} ms")
        print(f"  Std Latency: {values['std_latency']} ms")
        print(f"  Avg Packet Loss: {values['avg_packet_loss'] * 100:.4f}%")
        print(f"  Max Packet Loss: {values['max_packet_loss'] * 100:.4f}%")
        print(f"  Trials: {values['count']}")
        print('-' * 80)

    best_path = min(
        summary.items(),
        key=lambda item: (item[1]['avg_latency'], item[1]['avg_packet_loss'])
    )

    print('Best Route Under Simulated Mininet Statistics:')
    print(f"  {' -> '.join(best_path[0])}")
    print(f"  Avg Latency: {best_path[1]['avg_latency']} ms")
    print(f"  Avg Packet Loss: {best_path[1]['avg_packet_loss'] * 100:.4f}%")
    print(f"  Total Simulation Runtime: {execution_time:.2f} ms")

    chart_paths = simulator.plot_results(summary)
    print('\nGenerated Graphs:')
    for chart in chart_paths:
        print(f' - {chart}')


if __name__ == '__main__':
    main()
