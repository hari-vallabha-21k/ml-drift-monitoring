import pandas as pd
import numpy as np
import pickle
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import warnings
import sys
warnings.filterwarnings('ignore')

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent


class ProductionLogger:
    def __init__(self, model_path: str, output_dir: str = None):
        if output_dir is None:
            output_dir = str(PROJECT_ROOT / 'data' / 'production' / 'logs')
        
        self.model = self._load_model(model_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"[OK] Model loaded from: {model_path}")
        print(f"[PATH] Logs will be saved to: {output_dir}/")
        
    def _load_model(self, model_path: str):
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        return model
    
    def run_inference_on_batch(self, batch_path: str) -> pd.DataFrame:
        batch_data = pd.read_csv(batch_path)
        
        metadata_cols = ['batch_id', 'batch_date', 'data_source']
        identifier_cols = ['Customer ID']  # Remove ID columns used for training
        target_cols = ['Satisfaction Level', 'churn', 'target']  # Remove target columns
        
        feature_cols = [col for col in batch_data.columns 
                       if col not in metadata_cols and col not in identifier_cols and col not in target_cols]
        
        X = batch_data[feature_cols].copy()
        
        categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
        for col in categorical_cols:
            X[col] = pd.Categorical(X[col]).codes
        
        predictions = self.model.predict(X)
        prediction_proba = self.model.predict_proba(X)
        
        confidence_scores = np.max(prediction_proba, axis=1)
        
        first_class_prob = prediction_proba[:, 0] if prediction_proba.shape[1] > 0 else confidence_scores
        
        log_data = batch_data.copy()
        log_data['prediction'] = predictions
        log_data['confidence'] = confidence_scores
        log_data['first_class_probability'] = first_class_prob
        
        if 'Satisfaction Level' not in log_data.columns:
            pass
        
        log_data['inference_timestamp'] = datetime.now().isoformat()
        
        return log_data
    
    def process_all_batches(self, batch_dir: str = 'data/production') -> List[str]:
        batch_files = sorted(Path(batch_dir).glob('batch_*.csv'))
        
        if not batch_files:
            print(f"[WARN] No batch files found in {batch_dir}")
            return []
        
        print(f"\n[PROCESS] Processing {len(batch_files)} production batches...")
        
        log_files = []
        summary_stats = []
        
        for batch_file in batch_files:
            log_data = self.run_inference_on_batch(str(batch_file))
            
            log_filename = f"log_{batch_file.stem}.csv"
            log_path = self.output_dir / log_filename
            log_data.to_csv(log_path, index=False)
            log_files.append(str(log_path))
            
            stats = self._calculate_batch_stats(log_data, batch_file.stem)
            summary_stats.append(stats)
            
            print(f"  [OK] {batch_file.name} -> {log_filename}")
            print(f"    Avg Confidence: {stats['avg_confidence']:.3f} | "
                  f"Churn Rate: {stats['predicted_churn_rate']:.1%}")
        
        self._save_summary_stats(summary_stats)
        
        print(f"\n[OK] Processed {len(log_files)} batches")
        print(f"[DATA] Logs saved to: {self.output_dir}/")
        
        return log_files
    
    def _calculate_batch_stats(self, log_data: pd.DataFrame, batch_name: str) -> Dict:
        
        stats = {
            'batch_name': batch_name,
            'batch_date': log_data['batch_date'].iloc[0] if 'batch_date' in log_data else None,
            'num_predictions': len(log_data),
            'predicted_churn_rate': log_data['prediction'].mean(),
            'avg_confidence': log_data['confidence'].mean(),
            'min_confidence': log_data['confidence'].min(),
            'max_confidence': log_data['confidence'].max(),
            'std_confidence': log_data['confidence'].std(),
            'low_confidence_count': (log_data['confidence'] < 0.6).sum(),
            'low_confidence_rate': (log_data['confidence'] < 0.6).mean()
        }
        
        if 'actual' in log_data.columns:
            stats['actual_churn_rate'] = log_data['actual'].mean()
            stats['accuracy'] = log_data['correct'].mean()
        
        return stats
    
    def _save_summary_stats(self, summary_stats: List[Dict]):
        
        summary_df = pd.DataFrame(summary_stats)
        
        csv_path = self.output_dir / 'inference_summary.csv'
        summary_df.to_csv(csv_path, index=False)
        
        json_path = self.output_dir / 'inference_summary.json'
        summary_stats_serializable = [
            {k: float(v) if isinstance(v, (np.floating, np.integer)) else v 
             for k, v in record.items()}
            for record in summary_stats
        ]
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(summary_stats_serializable, f, indent=2)
        
        print(f"\n[DOC] Summary saved:")
        print(f"  - {csv_path}")
        print(f"  - {json_path}")
    
    def generate_confidence_report(self) -> Dict:
        log_files = sorted(self.output_dir.glob('log_batch_*.csv'))
        
        if not log_files:
            print("[WARN] No log files found for confidence analysis")
            return {}
        
        confidence_trends = []
        
        for log_file in log_files:
            log_data = pd.read_csv(log_file)
            
            confidence_trends.append({
                'batch': log_file.stem.replace('log_', ''),
                'mean': float(log_data['confidence'].mean()),
                'std': float(log_data['confidence'].std()),
                'p25': float(log_data['confidence'].quantile(0.25)),
                'p50': float(log_data['confidence'].quantile(0.50)),
                'p75': float(log_data['confidence'].quantile(0.75)),
                'low_conf_rate': float((log_data['confidence'] < 0.6).mean())
            })
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'num_batches': len(log_files),
            'confidence_trends': confidence_trends,
            'overall_confidence_decay': confidence_trends[-1]['mean'] - confidence_trends[0]['mean']
        }
        
        # Save report
        report_path = self.output_dir / 'confidence_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n[DATA] Confidence report saved: {report_path}")
        
        # Print insights
        decay = report['overall_confidence_decay']
        print(f"\n🔍 Confidence Insights:")
        print(f"  Initial avg confidence: {confidence_trends[0]['mean']:.3f}")
        print(f"  Final avg confidence: {confidence_trends[-1]['mean']:.3f}")
        print(f"  Overall change: {decay:+.3f} ({decay*100:+.1f}%)")
        
        if decay < -0.05:
            print("  [ALERT] Significant confidence decay detected!")
        
        return report


def main():
    print("=" * 60)
    print("[LOGGER] MODELGUARD PRODUCTION INFERENCE LOGGER")
    print("=" * 60)
    
    model_path = str(PROJECT_ROOT / 'model' / 'model.pkl')
    output_dir = str(PROJECT_ROOT / 'data' / 'production' / 'logs')
    
    logger = ProductionLogger(
        model_path=model_path,
        output_dir=output_dir
    )
    
    batch_dir = str(PROJECT_ROOT / 'data' / 'production')
    log_files = logger.process_all_batches(
        batch_dir=batch_dir
    )
    
    logger.generate_confidence_report()
    
    print("\n" + "=" * 60)
    print("[OK] PRODUCTION INFERENCE LOGGING COMPLETE")
    print("=" * 60)
    print(f"[PATH] Logs location: {output_dir}/")
    print(f"[DATA] Total logged batches: {len(log_files)}")
    print("\n🔜 Next step: Run drift detection (Phase 3)")


if __name__ == "__main__":
    main()