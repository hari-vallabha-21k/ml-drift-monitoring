import pandas as pd
import numpy as np
import json
import pickle
from pathlib import Path
from datetime import datetime
from typing import Dict, List
from scipy import stats
import warnings
import sys
warnings.filterwarnings('ignore')

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent


class BaselineGenerator:
    
    def __init__(self, train_data_path: str, model_path: str):
        self.train_data = pd.read_csv(train_data_path)
        self.model = self._load_model(model_path)
        self.baseline_predictions = self._generate_baseline_predictions()
        
        print(f"[OK] Loaded training data: {len(self.train_data)} rows")
        print(f"[OK] Loaded model from: {model_path}")
    
    def _load_model(self, model_path: str):
        with open(model_path, 'rb') as f:
            return pickle.load(f)
    
    def _generate_baseline_predictions(self) -> Dict:
        metadata_cols = ['batch_id', 'batch_date', 'data_source']
        identifier_cols = ['Customer ID']
        target_cols = ['Satisfaction Level', 'churn', 'target']
        
        feature_cols = [col for col in self.train_data.columns 
                       if col not in metadata_cols and col not in identifier_cols and col not in target_cols]
        
        X = self.train_data[feature_cols].copy()
        
        categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
        for col in categorical_cols:
            X[col] = pd.Categorical(X[col]).codes
        
        predictions = self.model.predict(X)
        prediction_proba = self.model.predict_proba(X)
        confidence_scores = np.max(prediction_proba, axis=1)
        
        return {
            'predictions': predictions,
            'confidence': confidence_scores,
            'first_class_probability': prediction_proba[:, 0]
        }
    
    def generate_feature_statistics(self) -> Dict:
        feature_stats = {}
        
        identifier_cols = ['Customer ID']
        target_cols = ['Satisfaction Level', 'churn', 'target']
        
        numeric_cols = self.train_data.select_dtypes(include=[np.number]).columns
        numeric_cols = [col for col in numeric_cols 
                       if col not in identifier_cols and col not in target_cols]
        
        for feature in numeric_cols:
            data = self.train_data[feature].dropna()
            
            feature_stats[feature] = {
                'type': 'numeric',
                'count': int(len(data)),
                'mean': float(data.mean()),
                'std': float(data.std()),
                'min': float(data.min()),
                'max': float(data.max()),
                'median': float(data.median()),
                'q25': float(data.quantile(0.25)),
                'q75': float(data.quantile(0.75)),
                'skewness': float(stats.skew(data)),
                'kurtosis': float(stats.kurtosis(data)),
                'histogram': self._create_histogram(data, bins=10),
                'percentiles': {
                    f'p{p}': float(data.quantile(p/100)) 
                    for p in [5, 10, 25, 50, 75, 90, 95, 99]
                }
            }
        
        return feature_stats
    
    def _create_histogram(self, data: pd.Series, bins: int = 10) -> Dict:
        counts, bin_edges = np.histogram(data, bins=bins)
        proportions = counts / len(data)
        
        return {
            'bins': [float(x) for x in bin_edges],
            'counts': [int(x) for x in counts],
            'proportions': [float(x) for x in proportions]
        }
    
    def generate_confidence_statistics(self) -> Dict:
        confidence = self.baseline_predictions['confidence']
        
        return {
            'mean': float(confidence.mean()),
            'std': float(confidence.std()),
            'min': float(confidence.min()),
            'max': float(confidence.max()),
            'median': float(np.median(confidence)),
            'q25': float(np.quantile(confidence, 0.25)),
            'q75': float(np.quantile(confidence, 0.75)),
            'histogram': self._create_histogram(pd.Series(confidence), bins=10),
            'percentiles': {
                f'p{p}': float(np.quantile(confidence, p/100))
                for p in [5, 10, 25, 50, 75, 90, 95, 99]
            },
            'low_confidence_rate': float((confidence < 0.6).mean()),
            'medium_confidence_rate': float(((confidence >= 0.6) & (confidence < 0.8)).mean()),
            'high_confidence_rate': float((confidence >= 0.8).mean())
        }
    
    def generate_prediction_statistics(self) -> Dict:
        predictions = self.baseline_predictions['predictions']
        first_class_proba = self.baseline_predictions['first_class_probability']
        
        return {
            'churn_rate': float(predictions.mean()),
            'no_churn_rate': float((1 - predictions).mean()),
            'avg_first_class_probability': float(first_class_proba.mean()),
            'std_first_class_probability': float(first_class_proba.std()),
            'probability_histogram': self._create_histogram(
                pd.Series(first_class_proba), bins=10
            )
        }
    
    def generate_correlation_matrix(self) -> Dict:
        numeric_cols = self.train_data.select_dtypes(include=[np.number]).columns
        numeric_cols = [col for col in numeric_cols 
                       if col not in ['churn', 'target', 'id', 'customer_id']]
        
        corr_matrix = self.train_data[numeric_cols].corr()
        
        return {
            'features': list(numeric_cols),
            'matrix': corr_matrix.values.tolist()
        }
    
    def save_baseline(self, output_path: str = None):
        if output_path is None:
            output_path = str(PROJECT_ROOT / 'storage' / 'baseline_stats.json')
        
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        baseline = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'train_data_size': len(self.train_data),
                'num_features': len(self.generate_feature_statistics()),
                'model_type': type(self.model).__name__
            },
            'feature_statistics': self.generate_feature_statistics(),
            'confidence_statistics': self.generate_confidence_statistics(),
            'prediction_statistics': self.generate_prediction_statistics(),
            'correlation_matrix': self.generate_correlation_matrix()
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(baseline, f, indent=2)
        
        print(f"\n[OK] Baseline statistics saved to: {output_path}")
        return baseline
    
    def generate_summary_report(self, baseline: Dict):
        print("\n" + "=" * 60)
        print("[DATA] BASELINE STATISTICS SUMMARY")
        print("=" * 60)
        
        features = baseline['feature_statistics']
        print(f"\n[FEATURES] Features analyzed: {len(features)}")
        for feature, stats_data in list(features.items())[:5]:
            print(f"  • {feature}: μ={stats_data['mean']:.2f}, σ={stats_data['std']:.2f}")
        if len(features) > 5:
            print(f"  ... and {len(features) - 5} more features")
        
        conf_stats = baseline['confidence_statistics']
        print(f"\n[CONFIDENCE] Model Confidence:")
        print(f"  • Average: {conf_stats['mean']:.3f}")
        print(f"  • Std Dev: {conf_stats['std']:.3f}")
        print(f"  • High confidence rate (>0.8): {conf_stats['high_confidence_rate']:.1%}")
        print(f"  • Low confidence rate (<0.6): {conf_stats['low_confidence_rate']:.1%}")
        
        pred_stats = baseline['prediction_statistics']
        print(f"\n[PREDICTIONS] Predictions:")
        print(f"  • Churn rate: {pred_stats['churn_rate']:.1%}")
        print(f"  • Avg first class probability: {pred_stats['avg_first_class_probability']:.3f}")
        
        print("\n" + "=" * 60)


def main():
    print("=" * 60)
    print("[BASELINE] MODELGUARD BASELINE GENERATOR")
    print("=" * 60)
    
    train_data_path = str(PROJECT_ROOT / 'data' / 'train.csv')
    model_path = str(PROJECT_ROOT / 'model' / 'model.pkl')
    output_path = str(PROJECT_ROOT / 'storage' / 'baseline_stats.json')
    
    generator = BaselineGenerator(
        train_data_path=train_data_path,
        model_path=model_path
    )
    
    baseline = generator.save_baseline(
        output_path=output_path
    )
    
    generator.generate_summary_report(baseline)
    
    print("\n[OK] BASELINE GENERATION COMPLETE")
    print("[NEXT] Run drift detection on production data")


if __name__ == "__main__":
    main()