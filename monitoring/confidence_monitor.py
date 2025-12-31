import pandas as pd
import numpy as np
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import warnings
import sys
warnings.filterwarnings('ignore')


SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent


class ConfidenceMonitor:
   
    THRESHOLDS = {
        'confidence_drop': {
            'low': 0.05,
            'medium': 0.10,
            'high': 0.10
        },
        'low_confidence_rate': {
            'low': 0.15,
            'medium': 0.25,
            'high': 0.25
        }
    }
    
    def __init__(self, baseline_path: str = None):
        if baseline_path is None:
            baseline_path = str(PROJECT_ROOT / 'storage' / 'baseline_stats.json')
        
        with open(baseline_path, 'r', encoding='utf-8') as f:
            self.baseline = json.load(f)
        
        self.baseline_confidence = self.baseline['confidence_statistics']
        
        print(f"[OK] Loaded baseline confidence statistics")
        print(f"   Baseline avg confidence: {self.baseline_confidence['mean']:.3f}")
    
    def analyze_batch_confidence(self, log_path: str) -> Dict:
        log_data = pd.read_csv(log_path)
        
        if 'confidence' not in log_data.columns:
            return {'error': 'No confidence scores found in log'}
        
        confidence_scores = log_data['confidence']
        
        current_stats = {
            'mean': float(confidence_scores.mean()),
            'std': float(confidence_scores.std()),
            'min': float(confidence_scores.min()),
            'max': float(confidence_scores.max()),
            'median': float(confidence_scores.median()),
            'q25': float(confidence_scores.quantile(0.25)),
            'q75': float(confidence_scores.quantile(0.75))
        }
        
        low_conf_count = (confidence_scores < 0.6).sum()
        medium_conf_count = ((confidence_scores >= 0.6) & (confidence_scores < 0.8)).sum()
        high_conf_count = (confidence_scores >= 0.8).sum()
        
        distribution = {
            'low_confidence_count': int(low_conf_count),
            'medium_confidence_count': int(medium_conf_count),
            'high_confidence_count': int(high_conf_count),
            'low_confidence_rate': float(low_conf_count / len(confidence_scores)),
            'medium_confidence_rate': float(medium_conf_count / len(confidence_scores)),
            'high_confidence_rate': float(high_conf_count / len(confidence_scores))
        }
        
        confidence_drop = self.baseline_confidence['mean'] - current_stats['mean']
        confidence_drop_percent = (confidence_drop / self.baseline_confidence['mean']) * 100
        
        abs_drop = abs(confidence_drop)
        if abs_drop < self.THRESHOLDS['confidence_drop']['low']:
            drop_severity = 'LOW'
            drop_status = 'STABLE'
        elif abs_drop < self.THRESHOLDS['confidence_drop']['medium']:
            drop_severity = 'MEDIUM'
            drop_status = 'MODERATE_DECAY'
        else:
            drop_severity = 'HIGH'
            drop_status = 'SEVERE_DECAY'
        
        low_conf_rate = distribution['low_confidence_rate']
        if low_conf_rate < self.THRESHOLDS['low_confidence_rate']['low']:
            rate_severity = 'LOW'
        elif low_conf_rate < self.THRESHOLDS['low_confidence_rate']['medium']:
            rate_severity = 'MEDIUM'
        else:
            rate_severity = 'HIGH'
        
        overall_severity = 'HIGH' if drop_severity == 'HIGH' or rate_severity == 'HIGH' else \
                          'MEDIUM' if drop_severity == 'MEDIUM' or rate_severity == 'MEDIUM' else 'LOW'
        
        batch_name = Path(log_path).stem.replace('log_', '')
        batch_date = log_data['batch_date'].iloc[0] if 'batch_date' in log_data else None
        
        return {
            'batch_name': batch_name,
            'batch_date': batch_date,
            'analysis_timestamp': datetime.now().isoformat(),
            'baseline_confidence': self.baseline_confidence['mean'],
            'current_confidence': current_stats['mean'],
            'confidence_drop': float(confidence_drop),
            'confidence_drop_percent': float(confidence_drop_percent),
            'drop_severity': drop_severity,
            'drop_status': drop_status,
            'statistics': current_stats,
            'distribution': distribution,
            'low_confidence_rate_severity': rate_severity,
            'overall_severity': overall_severity,
            'alerts': self._generate_alerts(
                confidence_drop, 
                distribution['low_confidence_rate'],
                overall_severity
            )
        }
    
    def _generate_alerts(self, confidence_drop: float, 
                        low_conf_rate: float, severity: str) -> List[str]:
        alerts = []
        
        if severity == 'HIGH':
            alerts.append("[WARN] CRITICAL: Significant confidence decay detected")
        elif severity == 'MEDIUM':
            alerts.append("[WARN] WARNING: Moderate confidence decay detected")
        
        if confidence_drop > 0.1:
            alerts.append(f"Confidence dropped by {confidence_drop*100:.1f}%")
        
        if low_conf_rate > 0.25:
            alerts.append(f"High rate of low-confidence predictions: {low_conf_rate:.1%}")
        
        if not alerts:
            alerts.append("[OK] Confidence levels are healthy")
        
        return alerts
    
    def analyze_all_batches(self, log_dir: str = None,
                           output_dir: str = None) -> List[Dict]:
        if log_dir is None:
            log_dir = str(PROJECT_ROOT / 'data' / 'production' / 'logs')
        if output_dir is None:
            output_dir = str(PROJECT_ROOT / 'storage' / 'confidence_reports')
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        log_files = sorted(Path(log_dir).glob('log_batch_*.csv'))
        
        if not log_files:
            print(f"[WARN] No log files found in {log_dir}")
            return []
        
        print(f"\n[SCANNING] Analyzing confidence for {len(log_files)} batches...")
        
        all_reports = []
        
        for log_file in log_files:
            confidence_report = self.analyze_batch_confidence(str(log_file))
            
            if 'error' in confidence_report:
                print(f"  [ERROR] {log_file.name}: {confidence_report['error']}")
                continue
            
            report_filename = f"confidence_report_{log_file.stem.replace('log_', '')}.json"
            report_path = Path(output_dir) / report_filename
            
            with open(report_path, 'w') as f:
                json.dump(confidence_report, f, indent=2)
            
            all_reports.append(confidence_report)
            
            severity_emoji = {
                'LOW': '[OK]',
                'MEDIUM': '[WARN]',
                'HIGH': '[HIGH]'
            }
            emoji = severity_emoji.get(confidence_report['overall_severity'], '[INFO]')
            
            print(f"  {emoji} {log_file.name}: "
                  f"Confidence: {confidence_report['current_confidence']:.3f} "
                  f"({confidence_report['confidence_drop_percent']:+.1f}%) | "
                  f"Low conf rate: {confidence_report['distribution']['low_confidence_rate']:.1%}")
        
        self._save_consolidated_report(all_reports, output_dir)
        
        print(f"\n[OK] Confidence analysis complete!")
        print(f"[FOLDER] Reports saved to: {output_dir}/")
        
        return all_reports
    
    def _save_consolidated_report(self, all_reports: List[Dict], output_dir: str):
        confidence_timeline = [
            {
                'batch': r['batch_name'],
                'date': r['batch_date'],
                'confidence': r['current_confidence'],
                'drop_percent': r['confidence_drop_percent'],
                'severity': r['overall_severity'],
                'low_conf_rate': r['distribution']['low_confidence_rate']
            }
            for r in all_reports
        ]
        
        confidences = [r['current_confidence'] for r in all_reports]
        
        consolidated = {
            'generated_at': datetime.now().isoformat(),
            'baseline_confidence': self.baseline_confidence['mean'],
            'total_batches': len(all_reports),
            'batches_with_high_decay': sum(
                1 for r in all_reports if r['overall_severity'] == 'HIGH'
            ),
            'batches_with_medium_decay': sum(
                1 for r in all_reports if r['overall_severity'] == 'MEDIUM'
            ),
            'confidence_trend': {
                'initial_confidence': confidences[0],
                'final_confidence': confidences[-1],
                'total_decay': confidences[0] - confidences[-1],
                'total_decay_percent': ((confidences[0] - confidences[-1]) / confidences[0]) * 100,
                'min_confidence': min(confidences),
                'max_confidence': max(confidences),
                'avg_confidence': np.mean(confidences)
            },
            'confidence_timeline': confidence_timeline,
            'recommendation': self._generate_recommendation(confidence_timeline)
        }
        
        output_path = Path(output_dir) / 'confidence_summary.json'
        with open(output_path, 'w') as f:
            json.dump(consolidated, f, indent=2)
        
        print(f"[DATA] Confidence summary: {output_path}")
        
        self._print_insights(consolidated)
    
    def _generate_recommendation(self, timeline: List[Dict]) -> str:
        high_severity_count = sum(1 for t in timeline if t['severity'] == 'HIGH')
        medium_severity_count = sum(1 for t in timeline if t['severity'] == 'MEDIUM')
        
        if high_severity_count >= 3:
            return "URGENT: Immediate model retraining required. Confidence has severely degraded."
        elif high_severity_count >= 1 or medium_severity_count >= 5:
            return "WARNING: Schedule model retraining soon. Confidence is declining."
        elif medium_severity_count >= 2:
            return "MONITOR: Watch confidence trends closely. Consider retraining if decay continues."
        else:
            return "HEALTHY: Model confidence is stable. Continue monitoring."
    
    def _print_insights(self, consolidated: Dict):
        print("\n" + "=" * 60)
        print("[DATA] CONFIDENCE DECAY INSIGHTS")
        print("=" * 60)
        
        trend = consolidated['confidence_trend']
        print(f"\n[TREND] Confidence Trend:")
        print(f"  - Baseline: {consolidated['baseline_confidence']:.3f}")
        print(f"  - Initial: {trend['initial_confidence']:.3f}")
        print(f"  - Final: {trend['final_confidence']:.3f}")
        print(f"  - Total decay: {trend['total_decay']:.3f} ({trend['total_decay_percent']:.1f}%)")
        
        print(f"\n[WARN] Severity Breakdown:")
        print(f"  - High decay batches: {consolidated['batches_with_high_decay']}")
        print(f"  - Medium decay batches: {consolidated['batches_with_medium_decay']}")
        
        print(f"\n[ADVICE] Recommendation:")
        print(f"  {consolidated['recommendation']}")
        
        print("=" * 60)


def main():
    print("=" * 60)
    print("[MONITOR] MODELGUARD CONFIDENCE MONITOR")
    print("=" * 60)
    
    baseline_path = str(PROJECT_ROOT / 'storage' / 'baseline_stats.json')
    log_dir = str(PROJECT_ROOT / 'data' / 'production' / 'logs')
    output_dir = str(PROJECT_ROOT / 'storage' / 'confidence_reports')
    
    monitor = ConfidenceMonitor(
        baseline_path=baseline_path
    )
    
    reports = monitor.analyze_all_batches(
        log_dir=log_dir,
        output_dir=output_dir
    )
    
    print("\n" + "=" * 60)
    print("[OK] CONFIDENCE MONITORING COMPLETE")
    print("=" * 60)
    print(f"[DATA] Analyzed batches: {len(reports)}")
    print(f"[NEXT] Run decision engine (decision_engine.py)")


if __name__ == "__main__":
    main()