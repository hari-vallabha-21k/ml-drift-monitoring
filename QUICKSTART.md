# ModelGuard Quick Start Guide

Get up and running with ModelGuard in 5 minutes!

## Installation

```bash
git clone https://github.com/yourusername/modelguard.git
cd modelguard
pip install -r requirements.txt
```

## Run Complete Pipeline (45 seconds)

```bash
python run_complete_pipeline.py
```

This automatically:
1. Trains a model on sample data
2. Generates production batches with drift
3. Logs predictions
4. Generates baseline statistics
5. Detects drift
6. Monitors confidence
7. Makes retraining decisions

## View Results

After the pipeline completes:

```bash
cat storage/decision_report.json
```

## Launch Dashboard

```bash
streamlit run dashboard/app.py
```

Then open: http://localhost:8501

## Key Files to Understand

| File | Purpose |
|------|---------|
| `train.py` | Train model on historical data |
| `data/production_simulator.py` | Generate production batches |
| `logging/data_logger.py` | Log predictions from model |
| `monitoring/baseline.py` | Create reference statistics |
| `monitoring/drift_detection.py` | Detect data/feature drift |
| `monitoring/confidence_monitor.py` | Track prediction confidence |
| `monitoring/decision_engine.py` | Recommend retraining |

## Check Drift Detection

```bash
cat storage/drift_reports/drift_summary.json
```

Look for:
- `avg_psi`: Population Stability Index (>0.2 = severe drift)
- `batches_with_drift`: Number of drifted batches
- `top_drifting_features`: Which features changed most

## Check Confidence Degradation

```bash
cat storage/confidence_reports/confidence_summary.json
```

Look for:
- `total_decay`: Total confidence drop %
- `batches_with_high_decay`: Critical degradation batches
- `recommendation`: Suggested action

## Integration Example

```python
from monitoring.decision_engine import DecisionEngine

engine = DecisionEngine(
    drift_report_path='storage/drift_reports/drift_summary.json',
    confidence_report_path='storage/confidence_reports/confidence_summary.json'
)

decision = engine.make_decision()

if decision['decision'] == 'FULL_RETRAIN':
    print("URGENT: Retrain model immediately")
elif decision['decision'] == 'PARTIAL_RETRAIN':
    print("Schedule retraining soon")
else:
    print("Continue monitoring")
```

## Customize Configuration

Edit `config/drift_config.json`:

```json
{
  "num_batches": 20,
  "batch_size": 1000,
  "drift_scenarios": {
    "Age": {"type": "gradual_shift", "magnitude": 0.2},
    "Total Spend": {"type": "sudden_shift", "magnitude": 0.3}
  }
}
```

## Common Tasks

### Train Custom Model
```bash
python train.py
```

### Generate Production Data
```bash
cd data && python production_simulator.py
```

### Log Predictions
```bash
cd logging && python data_logger.py
```

### Run Individual Monitoring Steps
```bash
cd monitoring
python baseline.py      # Generate baseline
python drift_detection.py  # Detect drift
python confidence_monitor.py  # Monitor confidence
python decision_engine.py  # Make decision
```

### Clean Results
```bash
rm -rf storage/drift_reports/* storage/confidence_reports/* storage/*.json
```

## Output Structure

After running, check:
```
storage/
├── baseline_stats.json           ← Reference statistics
├── drift_reports/
│   ├── drift_report_*.json      ← Per-batch analysis
│   └── drift_summary.json        ← Overall drift findings
├── confidence_reports/
│   ├── confidence_report_*.json ← Per-batch confidence
│   └── confidence_summary.json   ← Confidence trends
└── decision_report.json          ← Final recommendation
```

## Troubleshooting

**"File not found" errors**
- Ensure you're running from the project root
- Check that `train.py` has executed successfully
- Verify `data/train.csv` exists

**"Module not found" errors**
- Run `pip install -r requirements.txt`
- Check Python version (3.10+ required)

**Dashboard won't load**
- Install streamlit: `pip install streamlit`
- Run from project root: `streamlit run dashboard/app.py`

**Drift detection produces all zeros**
- This is normal for stable data
- Check `production_simulator.py` drift configuration
- Increase drift magnitude in `drift_config.json`

## Next Steps

1. ✅ Run the complete pipeline
2. ✅ View the dashboard
3. ✅ Customize drift scenarios
4. ✅ Integrate into your ML pipeline
5. ✅ Set up automated monitoring

## Documentation

- **GITHUB_README.md**: Full feature documentation
- **PRD.md**: Product requirements and design
- **CONTRIBUTING.md**: How to contribute

---

🚀 Happy monitoring!
