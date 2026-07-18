import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

from mininet_sdn_simulator import MininetTopologySimulator
from sdn_optimizer import EnterpriseNetwork, HybridOptimizer

HOST = '127.0.0.1'
PORT = 8000
UPDATE_INTERVAL_SECONDS = 2


class LiveMetricsSource:
    def __init__(self):
        self._lock = threading.Lock()
        self._latest = self._build_snapshot()

    def _build_snapshot(self):
        network = EnterpriseNetwork()
        optimizer = HybridOptimizer(network)
        promising_regions = optimizer.evolve_population_ga()
        optimal_path, fitness, stats = optimizer.local_search_pso(promising_regions)

        mininet = MininetTopologySimulator()
        records = mininet.run_trials(trials=40)
        summary = mininet.summarize(records)
        best_path, best_stats = min(
            summary.items(),
            key=lambda item: (item[1]['avg_latency'], item[1]['avg_packet_loss'])
        )

        return {
            'timestamp': time.time(),
            'pso_ga': {
                'name': 'PSO-GA Optimizer',
                'best_path': optimal_path,
                'fitness_score': round(fitness, 2),
                'avg_latency_ms': round(stats['latency'], 2),
                'avg_packet_loss_percent': round(stats['packet_loss'] * 100, 4),
                'fitness_meaning': 'Weighted route score where lower is better: it combines latency and packet loss penalty.',
                'latency_meaning': 'Average end-to-end delay for the selected route. Lower is better for responsiveness.',
                'packet_loss_meaning': 'Percentage of packets dropped on the route. Lower is better for reliability.',
            },
            'mininet': {
                'name': 'Mininet-style Simulation',
                'best_path': list(best_path),
                'avg_latency_ms': best_stats['avg_latency'],
                'median_latency_ms': best_stats['median_latency'],
                'std_latency_ms': best_stats['std_latency'],
                'avg_packet_loss_percent': round(best_stats['avg_packet_loss'] * 100, 4),
                'avg_latency_meaning': 'Mean latency across repeated trials. It shows the average route delay under simulated network stress.',
                'median_latency_meaning': 'Median latency across trials. It helps reduce the effect of short-lived spikes on the interpretation.',
                'std_latency_meaning': 'Latency spread or variability. Smaller values indicate a more stable path.',
                'packet_loss_meaning': 'Average packet loss in the simulated trial set. Lower indicates better reliability.',
            },
        }

    def refresh(self):
        snapshot = self._build_snapshot()
        with self._lock:
            self._latest = snapshot
        return snapshot

    def get_latest(self):
        with self._lock:
            return self._latest.copy()


LIVE_SOURCE = LiveMetricsSource()


HTML_PAGE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Realtime SDN Comparison Dashboard</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 24px; background: #f6f8fb; }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(280px, 1fr)); gap: 24px; }
    .card { background: #fff; border-radius: 10px; padding: 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
    .metric { margin-top: 10px; font-size: 16px; }
    .small { color: #64748b; font-size: 12px; }
    h1, h2 { margin-top: 0; }
    .api-note { margin-top: 18px; background: #eef6ff; padding: 14px; border-left: 4px solid #2563eb; border-radius: 8px; }
    .status-badge { display: inline-block; margin-left: 10px; padding: 4px 10px; border-radius: 999px; color: white; background: #16a34a; font-size: 12px; font-weight: bold; }
    .timeline { margin-top: 14px; background: #ffffff; border-radius: 10px; padding: 14px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
    .timeline ul { margin: 6px 0 0 18px; padding: 0; }
    .timeline li { margin-bottom: 6px; }
  </style>
</head>
<body>
  <h1>Realtime SDN Comparison Dashboard</h1>
  <p class="small">This page refreshes automatically from a local API every 2 seconds.</p>
  <div class="api-note">
    <strong>API interaction:</strong> the browser calls <code>/api/metrics</code> every 2 seconds, receives a JSON snapshot from the Python server, and updates the dashboard values in place without reloading the page.
    <span class="status-badge" id="statusBadge">LIVE</span>
  </div>
  <div class="timeline">
    <strong>Request / Response Timeline</strong>
    <ul id="timelineList"></ul>
  </div>
  <div class="grid">
    <section class="card" id="psoGA">
      <h2>PSO-GA Optimizer</h2>
      <div class="metric"><strong>Best Path:</strong> <span id="psoPath">--</span></div>
      <div class="metric"><strong>Fitness Score:</strong> <span id="psoFitness">--</span></div>
      <div class="metric"><strong>Avg Latency:</strong> <span id="psoLatency">--</span> ms</div>
      <div class="metric"><strong>Avg Packet Loss:</strong> <span id="psoLoss">--</span>%</div>
      <div class="metric"><strong>Meaning:</strong> <span id="psoMeaning">--</span></div>
    </section>
    <section class="card" id="mininet">
      <h2>Mininet-style Simulation</h2>
      <div class="metric"><strong>Best Path:</strong> <span id="miniPath">--</span></div>
      <div class="metric"><strong>Avg Latency:</strong> <span id="miniLatency">--</span> ms</div>
      <div class="metric"><strong>Median Latency:</strong> <span id="miniMedianLatency">--</span> ms</div>
      <div class="metric"><strong>Latency Std. Dev.:</strong> <span id="miniStdLatency">--</span> ms</div>
      <div class="metric"><strong>Avg Packet Loss:</strong> <span id="miniLoss">--</span>%</div>
      <div class="metric"><strong>Meaning:</strong> <span id="miniMeaning">--</span></div>
    </section>
  </div>
  <script>
    const timelineList = document.getElementById('timelineList');
    const statusBadge = document.getElementById('statusBadge');
    const events = [];

    function pushTimeline(message) {
      const stamp = new Date().toLocaleTimeString();
      events.unshift(`${stamp} - ${message}`);
      if (events.length > 5) {
        events.length = 5;
      }
      timelineList.innerHTML = events.map(event => `<li>${event}</li>`).join('');
    }

    async function loadMetrics() {
      const requestStarted = Date.now();
      pushTimeline('HTTP GET /api/metrics requested');
      statusBadge.textContent = 'REFRESHING';
      statusBadge.style.background = '#f59e0b';

      try {
        const response = await fetch('/api/metrics');
        const requestFinished = Date.now();
        const data = await response.json();
        const responseTime = requestFinished - requestStarted;

        document.getElementById('psoPath').textContent = data.pso_ga.best_path.join(' -> ');
        document.getElementById('psoFitness').textContent = data.pso_ga.fitness_score;
        document.getElementById('psoLatency').textContent = data.pso_ga.avg_latency_ms;
        document.getElementById('psoLoss').textContent = data.pso_ga.avg_packet_loss_percent;
        document.getElementById('psoMeaning').textContent = data.pso_ga.fitness_meaning + ' ' + data.pso_ga.latency_meaning + ' ' + data.pso_ga.packet_loss_meaning;

        document.getElementById('miniPath').textContent = data.mininet.best_path.join(' -> ');
        document.getElementById('miniLatency').textContent = data.mininet.avg_latency_ms;
        document.getElementById('miniMedianLatency').textContent = data.mininet.median_latency_ms;
        document.getElementById('miniStdLatency').textContent = data.mininet.std_latency_ms;
        document.getElementById('miniLoss').textContent = data.mininet.avg_packet_loss_percent;
        document.getElementById('miniMeaning').textContent = data.mininet.avg_latency_meaning + ' ' + data.mininet.median_latency_meaning + ' ' + data.mininet.std_latency_meaning + ' ' + data.mininet.packet_loss_meaning;

        pushTimeline(`HTTP 200 response received in ${responseTime} ms`);
        statusBadge.textContent = 'LIVE';
        statusBadge.style.background = '#16a34a';
      } catch (error) {
        pushTimeline(`Request failed: ${error.message}`);
        statusBadge.textContent = 'ERROR';
        statusBadge.style.background = '#dc2626';
      }
    }

    loadMetrics();
    setInterval(loadMetrics, 2000);
  </script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode('utf-8'))
            return

        if parsed.path == '/api/metrics':
            payload = LIVE_SOURCE.get_latest()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode('utf-8'))
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


class DashboardServer:
    def __init__(self, host='127.0.0.1', port=8000):
        self.host = host
        self.port = port
        self.server = HTTPServer((host, port), DashboardHandler)
        self._timer = threading.Thread(target=self._refresh_loop, daemon=True)

    def _refresh_loop(self):
        while True:
            LIVE_SOURCE.refresh()
            time.sleep(UPDATE_INTERVAL_SECONDS)

    def start(self):
        self._timer.start()
        print(f'Realtime dashboard server running at http://{self.host}:{self.port}')
        self.server.serve_forever()


if __name__ == '__main__':
    DashboardServer().start()
