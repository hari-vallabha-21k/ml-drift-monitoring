# ModelGuard: ML Model Drift Detection & Monitoring System

Production-grade monitoring system for detecting model degradation, data drift, and confidence decay in machine learning pipelines.

## Features

- **Statistical Drift Detection**: PSI (Population Stability Index) and KS (Kolmogorov-Smirnov) tests
- **Confidence Decay Monitoring**: Tracks prediction confidence scores over time
- **Intelligent Recommendations**: Automatic retraining decisions based on drift severity
- **Batch Processing**: Analyzes prediction logs in production batches
- **Interactive Dashboard**: Streamlit visualization of monitoring metrics
- **Production-Ready**: Designed for integration into ML operations pipelines

## Architecture

```
modelguard/
├── train.py                    # Model training pipeline
├── data/
│   ├── train.csv              # Training data
│   ├── simulator.py           # Sample data generator
│   └── production_simulator.py # Production batch generator
├── model/
│   ├── model.pkl              # Trained RandomForest classifier
│   └── model_metadata.json    # Feature names and metadata
├── logging/
│   └── data_logger.py         # Production inference logging
├── monitoring/
│   ├── baseline.py            # Baseline statistics generator
│   ├── drift_detection.py     # Drift detection engine
│   ├── confidence_monitor.py  # Confidence decay monitor
│   └── decision_engine.py     # Retraining decision logic
├── dashboard/
│   └── app.py                 # Streamlit visualization app
├── config/
│   └── drift_config.json      # Drift scenario configuration
└── storage/
    ├── baseline_stats.json    # Reference statistics
    ├── drift_reports/         # Drift analysis reports
    ├── confidence_reports/    # Confidence analysis reports
    └── decision_report.json   # Retraining recommendations
```

## Quick Start

### Installation

```bash
git clone https://github.com/yourusername/modelguard.git
cd modelguard
pip install -r requirement.txt
```

### Running the Complete Pipeline

```bash
python run_complete_pipeline.py
```

This executes the following phases in sequence:

1. **Phase 1 - Model Training** (`train.py`)
   - Trains RandomForestClassifier on e-commerce customer data
   - Saves model and metadata

2. **Phase 2 - Production Simulation** (`production_simulator.py`)
   - Generates 15 production batches with simulated drift scenarios
   - Creates realistic distribution shifts

3. **Phase 3 - Monitoring Pipeline**
   - **Baseline Generation** (`baseline.py`): Creates reference statistics
   - **Drift Detection** (`drift_detection.py`): Analyzes feature-level drift
   - **Confidence Monitoring** (`confidence_monitor.py`): Tracks confidence decay
   - **Decision Engine** (`decision_engine.py`): Generates retraining recommendations

4. **Phase 4 - Dashboard** (`dashboard/app.py`)
   - Interactive visualization of all monitoring metrics
   - Run: `streamlit run dashboard/app.py`

## Monitoring Metrics

### Drift Detection
- **PSI (Population Stability Index)**: Measures distribution shift per feature
  - LOW: PSI < 0.1
  - MEDIUM: 0.1 ≤ PSI < 0.2
  - HIGH: PSI ≥ 0.2

- **KS Test**: Kolmogorov-Smirnov test for distribution differences
  - Compares baseline percentiles against production data

### Confidence Monitoring
- Tracks mean confidence scores across batches
- Detects confidence decay patterns
- Identifies high-risk predictions (confidence < 0.6)

### Decision Engine
Recommends actions based on combined drift and confidence metrics:
- `NO_ACTION`: Model is stable
- `MONITOR`: Minor drift detected, watch trends
- `PARTIAL_RETRAIN`: Moderate drift, retrain on recent data
- `FULL_RETRAIN`: Severe drift, retrain on combined dataset

## Configuration

Edit `config/drift_config.json` to customize:
- Number of production batches
- Batch size
- Drift scenario types and magnitudes
- Feature-specific drift parameters

Example:
```json
{
  "num_batches": 15,
  "batch_size": 500,
  "drift_scenarios": {
    "Age": {"type": "gradual_shift", "magnitude": 0.15},
    "Total Spend": {"type": "gradual_shift", "magnitude": 0.20}
  }
}
```

## Key Components

### Baseline Generator (`baseline.py`)
Generates reference statistics from training data:
- Feature distributions (mean, std, percentiles)
- Confidence score distributions  
- Prediction statistics
- Correlation matrices

### Drift Detection (`drift_detection.py`)
Statistical analysis of production batches:
- Per-feature PSI calculation
- KS test for distribution comparison
- Overall drift severity assessment
- Top drifting features identification

### Confidence Monitor (`confidence_monitor.py`)
Tracks prediction confidence degradation:
- Per-batch confidence statistics
- Low-confidence prediction rates
- Confidence decay quantification
- Severity-based alerting

### Decision Engine (`decision_engine.py`)
Integrates drift and confidence metrics:
- Root cause analysis
- Specific action recommendations
- Business impact estimation
- Retraining priority scoring

## Output Structure

### Reports Generated
```
storage/
├── baseline_stats.json              # Master reference statistics
├── drift_reports/
│   ├── drift_report_YYYYMMDD.json  # Per-batch drift analysis
│   └── drift_summary.json            # Consolidated drift report
├── confidence_reports/
│   ├── confidence_report_YYYYMMDD.json
│   └── confidence_summary.json       # Confidence trends
└── decision_report.json              # Final recommendations
```

### JSON Structures
All outputs are JSON-serialized for easy integration with:
- ML monitoring platforms (DataDog, Weights & Biases)
- Alerting systems (PagerDuty, Slack)
- Data warehouses (BigQuery, Snowflake)

## Example Output

After running the pipeline, check monitoring results:

```bash
cat storage/decision_report.json
cat storage/drift_reports/drift_summary.json
cat storage/confidence_reports/confidence_summary.json
```

Dashboard visualization:
```bash
streamlit run dashboard/app.py
```

## API Integration

Use the monitoring modules directly in your ML pipeline:

```python
from monitoring.baseline import BaselineGenerator
from monitoring.drift_detection import DriftDetector
from monitoring.confidence_monitor import ConfidenceMonitor
from monitoring.decision_engine import DecisionEngine

baseline_gen = BaselineGenerator('data/train.csv', 'model/model.pkl')
baseline = baseline_gen.save_baseline()

detector = DriftDetector()
drift_reports = detector.analyze_all_batches('data/production/logs')

monitor = ConfidenceMonitor()
confidence_reports = monitor.analyze_all_batches()

engine = DecisionEngine()
decision = engine.make_decision()
```

## Performance

Pipeline execution times (on sample 500-row batches):
- Baseline Generation: ~30 seconds
- Drift Detection (15 batches): ~9 seconds
- Confidence Monitoring: ~4 seconds
- Decision Engine: <1 second

**Total**: ~45 seconds for complete monitoring analysis

## Use Cases

1. **Production ML Models**
   - Continuous monitoring of deployed models
   - Early warning system for model degradation
   - Automated retraining triggers

2. **A/B Testing**
   - Compare new model vs. baseline performance
   - Detect performance differences over time
   - Statistical significance testing

3. **Data Quality**
   - Monitor input feature distributions
   - Detect data pipeline issues
   - Alert on anomalous patterns

4. **Regulatory Compliance**
   - Track model performance metrics
   - Generate audit reports
   - Document model decisions

## Contributing

Contributions welcome! Areas for enhancement:
- Additional drift detection methods (ADWIN, DDM)
- Real-time streaming support
- Custom alerting integrations
- Advanced visualization features

## License

MIT License - see LICENSE file

## Citation

If you use ModelGuard in your research or projects, please cite:

```bibtex
@software{modelguard2025,
  title={ModelGuard: ML Model Drift Detection & Monitoring},
  author={Your Name},
  year={2025},
  url={https://github.com/yourusername/modelguard}
}
```

## Support

For issues, questions, or feature requests:
- Open an issue on GitHub
- Check existing documentation in README.md and PRD.md
- Review configuration examples in config/drift_config.json

---

Built with ❤️ for reliable ML systems
