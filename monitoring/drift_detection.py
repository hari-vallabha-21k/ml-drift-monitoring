import pandas as pd
import numpy as np
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
from scipy import stats
import warnings
import sys
warnings.filterwarnings('ignore')

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent


class DriftDetector:
    
    PSI_THRESHOLDS = {
        'low': 0.1,
        'medium': 0.2,
        'high': 0.2
    }
    
    KS_THRESHOLDS = {
        'low': 0.1,
        'medium': 0.2,
        'high': 0.2
    }
    
    def __init__(self, baseline_path: str = None):
        if baseline_path is None:
            baseline_path = str(PROJECT_ROOT / 'storage' / 'baseline_stats.json')
        
        with open(baseline_path, 'r', encoding='utf-8') as f:
            self.baseline = json.load(f)
        
        self.feature_stats = self.baseline['feature_statistics']
        print(f"[OK] Loaded baseline with {len(self.feature_stats)} features")
    
    def calculate_psi(self, baseline_proportions: List[float], 
                     current_proportions: List[float]) -> float:
        psi = 0.0
        
        for base_prop, curr_prop in zip(baseline_proportions, current_proportions):
            base_prop = max(base_prop, 0.0001)
            curr_prop = max(curr_prop, 0.0001)
            
            psi += (curr_prop - base_prop) * np.log(curr_prop / base_prop)
        
        return float(psi)
    
    def calculate_ks_statistic(self, baseline_data: np.ndarray, 
                               current_data: np.ndarray) -> Tuple[float, float]:
        ks_stat, p_value = stats.ks_2samp(baseline_data, current_data)
        return float(ks_stat), float(p_value)
    
    def detect_feature_drift_psi(self, feature_name: str, 
                                 production_data: pd.Series) -> Dict:
        if feature_name not in self.feature_stats:
            return {'error': f'Feature {feature_name} not in baseline'}
        
        baseline_hist = self.feature_stats[feature_name]['histogram']
        baseline_bins = baseline_hist['bins']
        baseline_proportions = baseline_hist['proportions']
        
        current_counts, _ = np.histogram(
            production_data.dropna(),
            bins=baseline_bins
        )
        current_proportions = current_counts / len(production_data.dropna())
        
        psi_score = self.calculate_psi(baseline_proportions, current_proportions)
        
        if psi_score < self.PSI_THRESHOLDS['low']:
            severity = 'LOW'
            status = 'STABLE'
        elif psi_score < self.PSI_THRESHOLDS['medium']:
            severity = 'MEDIUM'
            status = 'MODERATE_DRIFT'
        else:
            severity = 'HIGH'
            status = 'SEVERE_DRIFT'
        
        return {
            'feature': feature_name,
            'psi_score': psi_score,
            'severity': severity,
            'status': status,
            'baseline_mean': self.feature_stats[feature_name]['mean'],
            'current_mean': float(production_data.mean()),
            'mean_shift': float(production_data.mean() - self.feature_stats[feature_name]['mean']),
            'mean_shift_percent': float(
                (production_data.mean() - self.feature_stats[feature_name]['mean']) / 
                self.feature_stats[feature_name]['mean'] * 100
            )
        }
    
    def detect_feature_drift_ks(self, feature_name: str,
                               production_data: pd.Series) -> Dict:
        baseline_stats = self.feature_stats[feature_name]
        baseline_percentiles = baseline_stats.get('percentiles', {})
        
        baseline_data = np.array([
            float(baseline_percentiles.get(f'p{p}', 0)) 
            for p in [5, 10, 25, 50, 75, 90, 95, 99]
        ])
        
        prod_data_clean = production_data.dropna().values
        
        ks_stat, p_value = self.calculate_ks_statistic(
            baseline_data,
            prod_data_clean
        )
        
        if ks_stat < self.KS_THRESHOLDS['low']:
            severity = 'LOW'
            status = 'STABLE'
        elif ks_stat < self.KS_THRESHOLDS['medium']:
            severity = 'MEDIUM'
            status = 'MODERATE_DRIFT'
        else:
            severity = 'HIGH'
            status = 'SEVERE_DRIFT'
        
        return {
            'feature': feature_name,
            'ks_statistic': ks_stat,
            'p_value': p_value,
            'severity': severity,
            'status': status,
            'significant': p_value < 0.05
        }
    
    def detect_batch_drift(self, batch_data_path: str,
                          baseline_data_path: str = None) -> Dict:
        production_batch = pd.read_csv(batch_data_path)
        
        batch_name = Path(batch_data_path).stem
        batch_date = production_batch['batch_date'].iloc[0] if 'batch_date' in production_batch else None
        
        drift_results = {
            'batch_name': batch_name,
            'batch_date': batch_date,
            'analysis_timestamp': datetime.now().isoformat(),
            'features_analyzed': 0,
            'features_with_drift': 0,
            'overall_drift_severity': 'LOW',
            'feature_drift_details': []
        }
        
        drift_scores = []
        
        for feature_name in self.feature_stats.keys():
            if feature_name not in production_batch.columns:
                continue
            
            psi_result = self.detect_feature_drift_psi(
                feature_name,
                production_batch[feature_name]
            )
            
            ks_result = self.detect_feature_drift_ks(
                feature_name,
                production_batch[feature_name]
            )
            
            feature_result = {
                **psi_result,
                'ks_statistic': ks_result['ks_statistic'],
                'ks_p_value': ks_result['p_value'],
                'ks_significant': ks_result['significant']
            }
            
            drift_results['feature_drift_details'].append(feature_result)
            drift_results['features_analyzed'] += 1
            
            if psi_result['severity'] in ['MEDIUM', 'HIGH']:
                drift_results['features_with_drift'] += 1
                drift_scores.append(psi_result['psi_score'])
        
        if drift_scores:
            avg_psi = np.mean(drift_scores)
            if avg_psi > self.PSI_THRESHOLDS['high']:
                drift_results['overall_drift_severity'] = 'HIGH'
            elif avg_psi > self.PSI_THRESHOLDS['low']:
                drift_results['overall_drift_severity'] = 'MEDIUM'
        
        drift_results['average_psi_score'] = float(np.mean([
            f['psi_score'] for f in drift_results['feature_drift_details']
        ]))
        
        drift_results['drift_rate'] = drift_results['features_with_drift'] / drift_results['features_analyzed']
        
        return drift_results
    
    def analyze_all_batches(self, batch_dir: str = None,
                           output_dir: str = None) -> List[Dict]:
        if batch_dir is None:
            batch_dir = str(PROJECT_ROOT / 'data' / 'production')
        if output_dir is None:
            output_dir = str(PROJECT_ROOT / 'storage' / 'drift_reports')
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        batch_files = sorted(Path(batch_dir).glob('batch_*.csv'))
        
        if not batch_files:
            print(f"[WARN] No batch files found in {batch_dir}")
            return []
        
        print(f"\n[PROCESS] Analyzing drift for {len(batch_files)} batches...")
        
        all_reports = []
        
        for batch_file in batch_files:
            drift_report = self.detect_batch_drift(str(batch_file))
            
            report_filename = f"drift_report_{batch_file.stem}.json"
            report_path = Path(output_dir) / report_filename
            
            with open(report_path, 'w') as f:
                json.dump(drift_report, f, indent=2)
            
            all_reports.append(drift_report)
            
            severity_emoji = {
                'LOW': '✅',
                'MEDIUM': '⚠️',
                'HIGH': '🚨'
            }
            emoji = severity_emoji.get(drift_report['overall_drift_severity'], '❓')
            
            print(f"  {emoji} {batch_file.name}: "
                  f"{drift_report['overall_drift_severity']} drift | "
                  f"PSI: {drift_report['average_psi_score']:.3f} | "
                  f"Drifted: {drift_report['features_with_drift']}/{drift_report['features_analyzed']}")
        
        self._save_consolidated_report(all_reports, output_dir)
        
        print(f"\n[OK] Drift analysis complete!")
        print(f"📁 Reports saved to: {output_dir}/")
        
        return all_reports
    
    def _save_consolidated_report(self, all_reports: List[Dict], output_dir: str):
        
        consolidated = {
            'generated_at': datetime.now().isoformat(),
            'total_batches': len(all_reports),
            'batches_with_high_drift': sum(
                1 for r in all_reports if r['overall_drift_severity'] == 'HIGH'
            ),
            'batches_with_medium_drift': sum(
                1 for r in all_reports if r['overall_drift_severity'] == 'MEDIUM'
            ),
            'drift_timeline': [
                {
                    'batch': r['batch_name'],
                    'date': r['batch_date'],
                    'severity': r['overall_drift_severity'],
                    'avg_psi': r['average_psi_score'],
                    'drift_rate': r['drift_rate']
                }
                for r in all_reports
            ],
            'top_drifting_features': self._identify_top_drifting_features(all_reports)
        }
        
        output_path = Path(output_dir) / 'drift_summary.json'
        with open(output_path, 'w') as f:
            json.dump(consolidated, f, indent=2)
        
        print(f"[DATA] Consolidated report: {output_path}")
    
    def _identify_top_drifting_features(self, all_reports: List[Dict], top_n: int = 5) -> List[Dict]:
        
        feature_drift_scores = {}
        
        for report in all_reports:
            for feature_detail in report['feature_drift_details']:
                feature = feature_detail['feature']
                psi = feature_detail['psi_score']
                
                if feature not in feature_drift_scores:
                    feature_drift_scores[feature] = []
                feature_drift_scores[feature].append(psi)
        
        feature_avg_drift = {
            feature: np.mean(scores)
            for feature, scores in feature_drift_scores.items()
        }
        
        top_features = sorted(
            feature_avg_drift.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_n]
        
        return [
            {'feature': feature, 'avg_psi': float(psi)}
            for feature, psi in top_features
        ]


def main():
    print("=" * 60)
    print("[DRIFT] MODELGUARD DRIFT DETECTION ENGINE")
    print("=" * 60)
    
    baseline_path = str(PROJECT_ROOT / 'storage' / 'baseline_stats.json')
    batch_dir = str(PROJECT_ROOT / 'data' / 'production')
    output_dir = str(PROJECT_ROOT / 'storage' / 'drift_reports')
    
    detector = DriftDetector(
        baseline_path=baseline_path
    )
    
    reports = detector.analyze_all_batches(
        batch_dir=batch_dir,
        output_dir=output_dir
    )
    
    print("\n" + "=" * 60)
    print("[OK] DRIFT DETECTION COMPLETE")
    print("=" * 60)
    print(f"[DATA] Analyzed batches: {len(reports)}")
    print(f"[NEXT] Run confidence monitoring (Phase 4)")


if __name__ == "__main__":
    main()