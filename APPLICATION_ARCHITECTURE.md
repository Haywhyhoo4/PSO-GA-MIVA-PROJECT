# Application Architecture

This document captures the overall application architecture of the PSO-GA MIVA project using Mermaid.

## Flow Overview

```mermaid
flowchart LR
    user[User / Browser]

    subgraph core[Core Engines]
        optimizer[sdn_optimizer.py<br/>EnterpriseNetwork<br/>calculate_fitness()<br/>HybridOptimizer]
        simulator[mininet_sdn_simulator.py<br/>MininetTopologySimulator<br/>run_trials()<br/>summarize()<br/>plot_results()]
        compare[comparison_dashboard.py<br/>PSO-GA vs Mininet comparison]
    end

    subgraph service[Service and Processing Layer]
        api[realtime_comparison_dashboard.py<br/>LiveMetricsSource<br/>DashboardServer<br/>/api/metrics]
        analytics[Live Analytics Processor<br/>telemetry rows<br/>cost history<br/>entropy / variance<br/>anomaly detection<br/>statistics report]
        controls[Control Inputs<br/>status<br/>w1<br/>w2]
    end

    subgraph ui[Dashboard and Views]
        app[mininet_onos_streamlit/app.py<br/>Main live dashboard<br/>sidebar controls<br/>trigger button<br/>moving curves<br/>telemetry snapshot]
        arch[pages/02_Architecture.py<br/>Architecture page]
        stats[pages/03_Statistics.py<br/>Statistics page]
    end

    subgraph reports[Reports and Artifacts]
        stats_script[pso_ga_statistics/statistical_analysis.py<br/>standalone statistical analysis]
        stats_json[pso_ga_statistics/output/<br/>pso_ga_sdn_statistics.json]
        dashboard_fallback[mininet_onos_streamlit/data/<br/>pso_ga_sdn_statistics.json]
        sim_out[simulation_output/<br/>latency/loss graphs]
        comp_out[comparison_output/<br/>comparison_dashboard.png<br/>index.html]
        assets[assets/ + mininet_onos_streamlit/assets/<br/>architecture visuals]
        docs[README.md<br/>PROCESS_LOG.md<br/>mininet_onos_streamlit/README.md]
    end

    optimizer -->|baseline route logic| api
    simulator -->|trial metrics| api
    optimizer -->|comparison input| compare
    simulator -->|comparison input| compare

    api --> analytics
    controls --> api

    api -->|/api/metrics| app
    api -->|live payload| arch
    api -->|statistics_report| stats

    user --> app
    app -->|status, w1, w2| controls

    stats_script -->|writes report| stats_json
    stats_json -->|copied fallback| dashboard_fallback
    dashboard_fallback -->|fallback data| stats

    simulator --> sim_out
    compare --> comp_out
    assets --> arch
    docs --> app
    docs --> api
```

## Architecture Beta View

```mermaid
architecture-beta
    group user_side(client)[User Side]
    group core(cloud)[Core Engines]
    group service(server)[Service Layer]
    group ui(internet)[Dashboard Views]
    group artifacts(database)[Artifacts]

    service browser(client)[Browser] in user_side

    service optimizer(server)[sdn_optimizer.py] in core
    service simulator(server)[mininet_sdn_simulator.py] in core
    service comparator(server)[comparison_dashboard.py] in core

    service api(server)[realtime_comparison_dashboard.py] in service
    service analytics(server)[Live Analytics Processor] in service
    service controls(server)[Status / w1 / w2 Controls] in service

    service dashboard(server)[Streamlit Main App] in ui
    service architecture(server)[Architecture Page] in ui
    service statistics(server)[Statistics Page] in ui

    service stats_script(server)[statistical_analysis.py] in artifacts
    service stats_json(database)[Statistics JSON Output] in artifacts
    service fallback_json(database)[Dashboard Fallback JSON] in artifacts
    service sim_output(disk)[Simulation Charts] in artifacts
    service comp_output(disk)[Comparison HTML + PNG] in artifacts
    service assets(disk)[Architecture Assets] in artifacts
    service docs(disk)[Project Docs] in artifacts

    browser:R --> L:dashboard
    dashboard:R --> L:controls
    controls:R --> L:api

    optimizer:R --> L:api
    simulator:R --> L:api
    api:R --> L:analytics

    api:R --> L:dashboard
    api:R --> L:architecture
    api:R --> L:statistics

    optimizer:B --> T:comparator
    simulator:B --> T:comparator

    simulator:R --> L:sim_output
    comparator:R --> L:comp_output

    stats_script:R --> L:stats_json
    stats_json:R --> L:fallback_json
    fallback_json:T --> B:statistics

    assets:T --> B:architecture
    docs:T --> B:dashboard
    docs:T --> B:api
```

## Notes

- The local API is the source of truth for the live dashboard pages.
- The Streamlit main page sends selected status and weight values into the API request flow.
- The statistics page can still fall back to the copied JSON report if the live API is unavailable.
