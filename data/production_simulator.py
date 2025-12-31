import pandas as pd
import numpy as np
import json
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')


class ProductionDataSimulator:
    def __init__(self, baseline_data_path: str, config_path: str = None):
        self.baseline_data = pd.read_csv(baseline_data_path)
        self.config = self._load_config(config_path)
        
        self.baseline_stats = self._calculate_baseline_stats()
        
        print(f"✅ Loaded baseline data: {len(self.baseline_data)} rows")
        print(f"📊 Features: {list(self.baseline_data.columns)}")
        
    def _load_config(self, config_path: str) -> Dict:
        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                return json.load(f)
        
        return {
            "num_batches": 15,
            "batch_size": 500,
            "start_date": "2024-01-01",
            "batch_frequency_days": 7,
            "drift_scenarios": {
                "age": {"type": "gradual_shift", "magnitude": 0.3},
                "total_spend": {"type": "gradual_shift", "magnitude": 0.25},
                "days_since_last_purchase": {"type": "sudden_shift", "start_batch": 8, "magnitude": 0.4},
                "num_purchases": {"type": "variance_change", "magnitude": 0.5},
                "avg_transaction_value": {"type": "gradual_shift", "magnitude": 0.2}
            },
            "noise_level": 0.05
        }
    
    def _calculate_baseline_stats(self) -> Dict:
        stats = {}
        
        numeric_cols = self.baseline_data.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            stats[col] = {
                'mean': float(self.baseline_data[col].mean()),
                'std': float(self.baseline_data[col].std()),
                'min': float(self.baseline_data[col].min()),
                'max': float(self.baseline_data[col].max()),
                'median': float(self.baseline_data[col].median())
            }
        
        return stats
    
    def generate_production_batches(self, output_dir: str = 'data/production') -> List[str]:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        batch_files = []
        start_date = datetime.strptime(self.config['start_date'], '%Y-%m-%d')
        
        print(f"\n🔄 Generating {self.config['num_batches']} production batches...")
        print(f"📅 Starting from {start_date.strftime('%Y-%m-%d')}")
        
        for batch_idx in range(self.config['num_batches']):
            # Calculate batch date
            batch_date = start_date + timedelta(days=batch_idx * self.config['batch_frequency_days'])
            
            # Generate batch with progressive drift
            batch_data = self._generate_single_batch(batch_idx, batch_date)
            
            filename = f"batch_{batch_date.strftime('%Y%m%d')}.csv"
            filepath = Path(output_dir) / filename
            batch_data.to_csv(filepath, index=False)
            batch_files.append(str(filepath))
            
            drift_intensity = self._calculate_drift_intensity(batch_idx)
            print(f"  ✓ Batch {batch_idx+1:02d} | {batch_date.strftime('%Y-%m-%d')} | Drift: {drift_intensity:.1%}")
        
        print(f"\n✅ Generated {len(batch_files)} batches in '{output_dir}/'")
        return batch_files
    
    def _generate_single_batch(self, batch_idx: int, batch_date: datetime) -> pd.DataFrame:
        
        batch = self.baseline_data.sample(
            n=self.config['batch_size'], 
            replace=True
        ).copy()
        
        for feature, drift_config in self.config['drift_scenarios'].items():
            if feature in batch.columns:
                batch[feature] = self._apply_drift(
                    batch[feature], 
                    drift_config, 
                    batch_idx
                )
        
        batch['batch_id'] = batch_idx
        batch['batch_date'] = batch_date.strftime('%Y-%m-%d')
        batch['data_source'] = 'production'
        
        return batch
    
    def _apply_drift(self, feature_data: pd.Series, drift_config: Dict, batch_idx: int) -> pd.Series:
        drift_type = drift_config['type']
        magnitude = drift_config['magnitude']
        
        if drift_type == 'gradual_shift':
            # Linear drift: increases gradually with each batch
            drift_factor = 1 + (magnitude * batch_idx / self.config['num_batches'])
            return feature_data * drift_factor
        
        elif drift_type == 'sudden_shift':
            # Sudden change at specific batch
            start_batch = drift_config.get('start_batch', self.config['num_batches'] // 2)
            if batch_idx >= start_batch:
                return feature_data * (1 + magnitude)
            return feature_data
        
        elif drift_type == 'variance_change':
            # Increase variance while keeping mean
            noise = np.random.normal(0, magnitude * feature_data.std(), len(feature_data))
            return feature_data + noise * (batch_idx / self.config['num_batches'])
        
        elif drift_type == 'seasonal':
            # Periodic fluctuation
            period = drift_config.get('period', 4)
            phase = (batch_idx % period) / period * 2 * np.pi
            seasonal_factor = 1 + magnitude * np.sin(phase)
            return feature_data * seasonal_factor
        
        return feature_data
    
    def _calculate_drift_intensity(self, batch_idx: int) -> float:
        total_drift = 0
        num_features = len(self.config['drift_scenarios'])
        
        for drift_config in self.config['drift_scenarios'].values():
            if drift_config['type'] == 'gradual_shift':
                total_drift += drift_config['magnitude'] * batch_idx / self.config['num_batches']
            elif drift_config['type'] == 'sudden_shift':
                start_batch = drift_config.get('start_batch', self.config['num_batches'] // 2)
                if batch_idx >= start_batch:
                    total_drift += drift_config['magnitude']
        
        return total_drift / num_features if num_features > 0 else 0
    
    def generate_drift_report(self, output_path: str = 'production/drift_manifest.json'):
        report = {
            'generation_timestamp': datetime.now().isoformat(),
            'config': self.config,
            'baseline_stats': self.baseline_stats,
            'expected_drift_timeline': []
        }
        
        for batch_idx in range(self.config['num_batches']):
            batch_date = datetime.strptime(self.config['start_date'], '%Y-%m-%d') + \
                        timedelta(days=batch_idx * self.config['batch_frequency_days'])
            
            report['expected_drift_timeline'].append({
                'batch_id': batch_idx,
                'date': batch_date.strftime('%Y-%m-%d'),
                'drift_intensity': self._calculate_drift_intensity(batch_idx)
            })
        
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"📄 Drift manifest saved to: {output_path}")
        return report


def main():
    print("=" * 60)
    print("🚀 MODELGUARD PRODUCTION DATA SIMULATOR")
    print("=" * 60)
    
    simulator = ProductionDataSimulator(
        baseline_data_path='train.csv',
        config_path='../config/drift_config.json'  # Will use defaults if not found
    )
    
    # Generate batches
    batch_files = simulator.generate_production_batches(
        output_dir='production'
    )
    
    simulator.generate_drift_report()
    
    print("\n" + "=" * 60)
    print("✅ PRODUCTION DATA GENERATION COMPLETE")
    print("=" * 60)
    print(f"📁 Location: data/production/")
    print(f"📊 Total batches: {len(batch_files)}")
    print(f"📈 Drift scenarios: {len(simulator.config['drift_scenarios'])}")
    print("\n🔜 Next step: Run inference on production batches (Phase 2.2)")


if __name__ == "__main__":
    main()