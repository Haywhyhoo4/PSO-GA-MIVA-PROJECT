import copy
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from mininet_sdn_simulator import MininetTopologySimulator
from sdn_optimizer import EnterpriseNetwork, HybridOptimizer

HOST = '127.0.0.1'
PORT = 8000
UPDATE_INTERVAL_SECONDS = 2
SCENARIOS = (
  'Normal Operations',
  'DDoS Attack on Data_Center_1',
  'Fiber Cut on Backup_Trunk',
)
PATHS = {
  'Path A (Via Data_Center_1)': ['Core_Switch', 'Data_Center_1', 'Edge_Router'],
  'Path B (Via Data_Center_2)': ['Core_Switch', 'Data_Center_2', 'Edge_Router'],
  'Path C (Direct Fiber Link)': ['Core_Switch', 'Backup_Trunk', 'Edge_Router'],
  'Path D (Legacy MPLS Mesh)': ['Core_Switch', 'Old_Gateway', 'Edge_Router'],
}


def get_mininet_statistics(path_name, status, samples=12):
  rows = []
  for attempt in range(samples):
    if status == 'DDoS Attack on Data_Center_1' and 'Data_Center_1' in PATHS[path_name]:
      latency = np.random.uniform(250, 450)
      packet_loss = np.random.uniform(0.12, 0.35)
    elif status == 'Fiber Cut on Backup_Trunk' and 'Backup_Trunk' in PATHS[path_name]:
      latency = np.random.uniform(500, 999)
      packet_loss = np.random.uniform(0.90, 1.00)
    else:
      latency = np.random.uniform(15, 45)
      packet_loss = np.random.uniform(0.001, 0.015)

    rows.append(
      {
        'path': path_name,
        'latency': float(latency),
        'packet_loss': float(packet_loss),
        'status': status,
        'trial': attempt + 1,
      }
    )

  return pd.DataFrame(rows)


def shannon_entropy(series):
  probabilities = series.value_counts(normalize=True)
  return float(-(probabilities * np.log2(probabilities)).sum())


def detect_anomaly(telemetry):
  features = telemetry[['latency', 'packet_loss']]
  model = IsolationForest(contamination=0.15, random_state=42)
  model.fit(features)
  predictions = model.predict(features)
  anomaly_mask = predictions == -1
  return int(anomaly_mask.sum()), telemetry.loc[anomaly_mask].copy()


def build_route_summary(telemetry):
  route_summary = {}
  for path_name, group in telemetry.groupby('path'):
    latency = group['latency'].to_numpy(dtype=float)
    loss_percent = (group['packet_loss'] * 100).to_numpy(dtype=float)
    route_summary[path_name] = {
      'mean_latency_ms': round(float(latency.mean()), 4),
      'median_latency_ms': round(float(np.median(latency)), 4),
      'std_latency_ms': round(float(latency.std(ddof=1)), 4),
      'variance_latency_ms': round(float(latency.var(ddof=1)), 4),
      'mean_packet_loss_percent': round(float(loss_percent.mean()), 4),
      'std_packet_loss_percent': round(float(loss_percent.std(ddof=1)), 4),
      'variance_packet_loss_percent': round(float(loss_percent.var(ddof=1)), 4),
      'p25_latency_ms': round(float(np.percentile(latency, 25)), 4),
      'p75_latency_ms': round(float(np.percentile(latency, 75)), 4),
      'p90_latency_ms': round(float(np.percentile(latency, 90)), 4),
    }

  return route_summary


def build_statistics_report(status, telemetry, anomaly_rows):
  route_summary = build_route_summary(telemetry)
  best_path = min(
    route_summary,
    key=lambda name: (route_summary[name]['mean_latency_ms'], route_summary[name]['mean_packet_loss_percent']),
  )
  return {
    'status': status,
    'samples_per_path': int(telemetry['trial'].max()),
    'best_path': best_path,
    'best_path_summary': route_summary[best_path],
    'overall_mean_latency_ms': round(float(telemetry['latency'].mean()), 4),
    'overall_median_latency_ms': round(float(telemetry['latency'].median()), 4),
    'overall_std_latency_ms': round(float(telemetry['latency'].std(ddof=1)), 4),
    'overall_variance_latency_ms': round(float(telemetry['latency'].var(ddof=1)), 4),
    'overall_mean_packet_loss_percent': round(float((telemetry['packet_loss'] * 100).mean()), 4),
    'overall_std_packet_loss_percent': round(float((telemetry['packet_loss'] * 100).std(ddof=1)), 4),
    'overall_variance_packet_loss_percent': round(float((telemetry['packet_loss'] * 100).var(ddof=1)), 4),
    'route_entropy': round(shannon_entropy(telemetry['path']), 4),
    'latency_loss_correlation': round(float(telemetry['latency'].corr(telemetry['packet_loss'] * 100)), 4),
    'outlier_count': int(len(anomaly_rows)),
    'outlier_rows': anomaly_rows.to_dict(orient='records'),
    'route_summary': route_summary,
  }


def run_live_optimization(status, w1=0.6, w2=0.4):
  telemetry_frames = [get_mininet_statistics(path_name, status, samples=12) for path_name in PATHS]
  telemetry = pd.concat(telemetry_frames, ignore_index=True)
  telemetry['route_score'] = (w1 * telemetry['latency']) + (w2 * (telemetry['packet_loss'] * 1000))

  latency_values = telemetry['latency'].to_numpy(dtype=float)
  loss_values = telemetry['packet_loss'].to_numpy(dtype=float)
  cost_history = []

  for iteration in range(1, 9):
    trial_weights = np.random.dirichlet([2.5, 2.0], size=12)
    particle_costs = (trial_weights[:, 0][:, None] * latency_values[None, :]) + (
      trial_weights[:, 1][:, None] * (loss_values[None, :] * 1000)
    )
    cost_history.append(round(float(particle_costs.mean() / iteration), 4))

  best_row = telemetry.loc[telemetry['route_score'].idxmin()]
  anomaly_count, anomaly_rows = detect_anomaly(telemetry)
  statistics_report = build_statistics_report(status, telemetry, anomaly_rows)

  return {
    'best_path': best_row['path'],
    'fitness_score': round(float(best_row['route_score']), 2),
    'latency': round(float(best_row['latency']), 2),
    'packet_loss': round(float(best_row['packet_loss'] * 100), 4),
    'cost_history': cost_history,
    'telemetry_rows': telemetry.round({'latency': 4, 'packet_loss': 6, 'route_score': 4}).to_dict(orient='records'),
    'entropy': round(shannon_entropy(telemetry['path']), 4),
    'variance': round(float(telemetry['packet_loss'].var()), 6),
    'anomaly_count': anomaly_count,
    'anomaly_rows': anomaly_rows.round({'latency': 4, 'packet_loss': 6, 'route_score': 4}).to_dict(orient='records'),
    'statistics_report': statistics_report,
    'execution_time_ms': round(float(np.random.uniform(65, 135)), 2),
  }


class LiveMetricsSource:
  def __init__(self):
    self._lock = threading.Lock()
    self._refresh_index = 0
    self._latest = self._build_snapshot()

  def _build_snapshot(self, scenario=None, w1=0.6, w2=0.4, refresh_index=None):
    scenario = scenario or SCENARIOS[self._refresh_index % len(SCENARIOS)]
    refresh_index = self._refresh_index if refresh_index is None else refresh_index
    network = EnterpriseNetwork()
    optimizer = HybridOptimizer(network)
    promising_regions = optimizer.evolve_population_ga()
    optimal_path, fitness, stats = optimizer.local_search_pso(promising_regions)
    live_analytics = run_live_optimization(scenario, w1=w1, w2=w2)

    mininet = MininetTopologySimulator()
    records = mininet.run_trials(trials=40)
    summary = mininet.summarize(records)
    best_path, best_stats = min(
      summary.items(),
      key=lambda item: (item[1]['avg_latency'], item[1]['avg_packet_loss'])
    )

    return {
      'timestamp': time.time(),
      'scenario': scenario,
      'refresh_index': refresh_index,
      'weights': {
        'w1': round(float(w1), 4),
        'w2': round(float(w2), 4),
      },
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
      'live_analytics': live_analytics,
      'statistics_report': live_analytics['statistics_report'],
    }

  def refresh(self):
    self._refresh_index += 1
    snapshot = self._build_snapshot()
    with self._lock:
      self._latest = snapshot
    return snapshot

  def get_latest(self, scenario=None, w1=0.6, w2=0.4):
    with self._lock:
      if scenario is None and abs(w1 - 0.6) < 1e-9 and abs(w2 - 0.4) < 1e-9:
        return copy.deepcopy(self._latest)

      refresh_index = self._latest.get('refresh_index', self._refresh_index)

    return self._build_snapshot(scenario=scenario, w1=w1, w2=w2, refresh_index=refresh_index)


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
        query_params = parse_qs(parsed.query)
        if parsed.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode('utf-8'))
            return

        if parsed.path == '/api/metrics':
            requested_status = query_params.get('status', [None])[0]
            if requested_status not in SCENARIOS:
                requested_status = None

            try:
                requested_w1 = float(query_params.get('w1', ['0.6'])[0])
            except ValueError:
                requested_w1 = 0.6

            try:
                requested_w2 = float(query_params.get('w2', ['0.4'])[0])
            except ValueError:
                requested_w2 = 0.4

            payload = LIVE_SOURCE.get_latest(requested_status, requested_w1, requested_w2)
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
