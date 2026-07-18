# PSO-GA SDN Statistical Analysis Subproject

This folder contains a focused statistical analysis script for the PSO-GA-based SDN optimisation workflow.

## Goal

The script calculates the key statistical ideas that support route selection, resilience assessment, and optimisation interpretation in the SDN dashboard flow.

## Statistics Covered

- mean latency and mean packet loss
- median latency
- variance and standard deviation
- coefficient of variation
- route-wise quartiles and percentiles
- Shannon entropy of route distribution
- correlation between latency and packet loss
- outlier detection using z-score style thresholds
- best-path selection based on mean latency and mean packet loss

## Run it

From the project root:

```bash
python pso_ga_statistics/statistical_analysis.py
```

## Output

The script writes a JSON report to:

```text
pso_ga_statistics/output/pso_ga_sdn_statistics.json
```

## Notes

This analysis is intentionally self-contained so it can be used as a documentation and reproducibility helper for the optimisation pipeline.
