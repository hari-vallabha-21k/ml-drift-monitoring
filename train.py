import pandas as pd
import numpy as np
import pickle
from pathlib import Path
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, 
    f1_score, roc_auc_score, classification_report, confusion_matrix
)
import warnings
warnings.filterwarnings('ignore')


class ModelTrainer:
    def __init__(self, data_path: str = 'data/train.csv', target_col: str = 'Satisfaction Level'):
        print("=" * 60)
        print("[ROCKET] MODELGUARD MODEL TRAINER")
        print("=" * 60)
        
        self.data_path = data_path
        self.target_col = target_col
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.label_encoders = {}
        
        self.X_train, self.X_test, self.y_train, self.y_test = self._load_and_prepare_data()
        
    def _load_and_prepare_data(self):
        if not Path(self.data_path).exists():
            print(f"\n[ERROR] ERROR: Training data not found at {self.data_path}")
            print("\n[NOTE] Creating sample e-commerce dataset...")
            self._create_sample_dataset()
        
        df = pd.read_csv(self.data_path)
        print(f"\n[OK] Loaded training data: {len(df)} rows")
        print(f"[METRICS] Columns: {list(df.columns)}")
        
        if self.target_col not in df.columns:
            raise ValueError(f"Target column '{self.target_col}' not found in data!")
        
        X = df.drop(columns=[self.target_col])
        y = df[self.target_col]
        
        if y.dtype == 'object':
            print(f"[PROCESS] Converting target '{self.target_col}' to numeric...")
            from sklearn.preprocessing import LabelEncoder
            le = LabelEncoder()
            y = le.fit_transform(y)
            self.label_encoders[self.target_col] = le
        
        non_numeric_cols = X.select_dtypes(exclude=[np.number]).columns.tolist()
        if len(non_numeric_cols) > 0:
            print(f"[PROCESS] Encoding categorical columns: {non_numeric_cols}")
            from sklearn.preprocessing import LabelEncoder
            
            for col in non_numeric_cols:
                le = LabelEncoder()
                X[col] = le.fit_transform(X[col].astype(str))
                self.label_encoders[col] = le
        
        id_cols = [col for col in X.columns if 'id' in col.lower()]
        if id_cols:
            print(f"[TRASH] Removing identifier columns: {id_cols}")
            X = X.drop(columns=id_cols)
        
        self.feature_names = list(X.columns)
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"\n[PACKAGE] Data Split:")
        print(f"   Training set: {len(X_train)} samples")
        print(f"   Test set: {len(X_test)} samples")
        print(f"   Features: {len(self.feature_names)}")
        if y.dtype in [int, np.integer]:
            print(f"   Target balance: {y.mean():.1%}")
        
        return X_train, X_test, y_train, y_test
    
    def _create_sample_dataset(self):
        np.random.seed(42)
        n_samples = 5000
        
        print(f"   Generating {n_samples} sample customers...")
        
        data = {
            'age': np.random.normal(35, 12, n_samples).clip(18, 70),
            'total_spend': np.random.exponential(500, n_samples).clip(10, 5000),
            'num_purchases': np.random.poisson(8, n_samples).clip(1, 50),
            'days_since_last_purchase': np.random.exponential(30, n_samples).clip(1, 365),
            'avg_transaction_value': np.random.normal(100, 50, n_samples).clip(10, 500),
            'session_duration': np.random.exponential(15, n_samples).clip(1, 120),
            'num_returns': np.random.poisson(2, n_samples).clip(0, 20),
            'email_open_rate': np.random.beta(2, 5, n_samples)
        }
        
        df = pd.DataFrame(data)
        
        churn_prob = (
            0.1 +  # Base churn rate
            0.3 * (df['days_since_last_purchase'] > 90).astype(int) +  # Inactive users
            0.2 * (df['num_purchases'] < 3).astype(int) +  # Low engagement
            0.15 * (df['num_returns'] > 5).astype(int) +  # High returns
            -0.15 * (df['total_spend'] > 1000).astype(int)  # High spenders less likely
        ).clip(0, 1)
        
        df['churn'] = (np.random.random(n_samples) < churn_prob).astype(int)
        
        Path('data').mkdir(exist_ok=True)
        df.to_csv(self.data_path, index=False)
        
        print(f"   ✅ Sample dataset created: {self.data_path}")
        print(f"   📊 Churn rate: {df['churn'].mean():.1%}")
    
    def train_model(self):
        print("\n" + "=" * 60)
        print("[TARGET] TRAINING MODEL")
        print("=" * 60)
        
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            random_state=42,
            n_jobs=-1
        )
        
        print("\n[TREE] Training Random Forest Classifier...")
        print(f"   Parameters: 100 trees, max_depth=10")
        
        self.model.fit(self.X_train, self.y_train)
        
        print("   [OK] Training complete!")
        
        feature_importance = pd.DataFrame({
            'feature': self.feature_names,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print(f"\n[METRICS] Top 5 Important Features:")
        for idx, row in feature_importance.head(5).iterrows():
            print(f"   {row['feature']:30s} {row['importance']:.4f}")
    
    def evaluate_model(self):
        print("\n" + "=" * 60)
        print("[CHART] MODEL EVALUATION")
        print("=" * 60)
        
        y_pred = self.model.predict(self.X_test)
        
        metrics = {
            'accuracy': accuracy_score(self.y_test, y_pred),
            'precision': precision_score(self.y_test, y_pred, average='weighted', zero_division=0),
            'recall': recall_score(self.y_test, y_pred, average='weighted', zero_division=0),
            'f1_score': f1_score(self.y_test, y_pred, average='weighted', zero_division=0)
        }
        
        print(f"\n[TARGET] Performance Metrics:")
        print(f"   Accuracy:  {metrics['accuracy']:.3f}")
        print(f"   Precision: {metrics['precision']:.3f}")
        print(f"   Recall:    {metrics['recall']:.3f}")
        print(f"   F1 Score:  {metrics['f1_score']:.3f}")
        
        # Confusion matrix
        cm = confusion_matrix(self.y_test, y_pred)
        print(f"\n[METRICS] Confusion Matrix:")
        print(f"   Shape: {cm.shape} (Classes: {len(np.unique(self.y_test))})")
        print(f"   {cm}")
        
        print(f"\n[DOC] Detailed Classification Report:")
        unique_classes = sorted(np.unique(self.y_test))
        target_names = [f"Class_{c}" for c in unique_classes]
        print(classification_report(self.y_test, y_pred, target_names=target_names, zero_division=0))
        
        return metrics
    
    def save_model(self, model_path: str = 'model/model.pkl'):
        
        Path(model_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)
        
        print(f"\n[SAVE] Model saved to: {model_path}")
        
        metadata = {
            'model_type': type(self.model).__name__,
            'feature_names': self.feature_names,
            'training_date': datetime.now().isoformat(),
            'training_samples': len(self.X_train),
            'test_samples': len(self.X_test),
            'features_count': len(self.feature_names)
        }
        
        metadata_path = model_path.replace('.pkl', '_metadata.json')
        import json
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"[DOC] Metadata saved to: {metadata_path}")
    
    def generate_training_report(self, metrics: dict, output_path: str = 'model/training_report.txt'):
        
        report = []
        report.append("=" * 70)
        report.append("MODELGUARD - MODEL TRAINING REPORT")
        report.append("=" * 70)
        report.append(f"\nTraining Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Model Type: {type(self.model).__name__}")
        report.append(f"\nDataset Information:")
        report.append(f"  - Training samples: {len(self.X_train)}")
        report.append(f"  - Test samples: {len(self.X_test)}")
        report.append(f"  - Features: {len(self.feature_names)}")
        
        unique, counts = np.unique(self.y_train, return_counts=True)
        class_dist = {f"Class_{c}": int(cnt) for c, cnt in zip(unique, counts)}
        report.append(f"  - Target distribution: {class_dist}")
        
        report.append(f"\nModel Performance:")
        report.append(f"  - Accuracy:  {metrics['accuracy']:.3f}")
        report.append(f"  - Precision: {metrics['precision']:.3f}")
        report.append(f"  - Recall:    {metrics['recall']:.3f}")
        report.append(f"  - F1 Score:  {metrics['f1_score']:.3f}")
        
        report.append(f"\nFeatures Used:")
        for i, feature in enumerate(self.feature_names, 1):
            report.append(f"  {i}. {feature}")
        
        report.append(f"\nTop 5 Important Features:")
        feature_importance = pd.DataFrame({
            'feature': self.feature_names,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        for idx, row in feature_importance.head(5).iterrows():
            report.append(f"  - {row['feature']:30s} {row['importance']:.4f}")
        
        report.append("\n" + "=" * 70)
        report.append("[OK] Model is ready for deployment and monitoring")
        report.append("=" * 70)
        
        report_text = "\n".join(report)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f"\n[DOC] Training report saved to: {output_path}")
        
        return report_text


def main():
    trainer = ModelTrainer(data_path='data/train.csv', target_col='Satisfaction Level')
    
    trainer.train_model()
    
    metrics = trainer.evaluate_model()
    
    trainer.save_model(model_path='model/model.pkl')
    
    trainer.generate_training_report(metrics)
    
    print("\n" + "=" * 60)
    print("[OK] MODEL TRAINING COMPLETE")
    print("=" * 60)
    print("\n[NEXT] Next Steps:")
    print("   1. Run: python data/production_simulator.py")
    print("   2. Run: python utils/data_logger.py")
    print("   3. Run: python monitoring/baseline.py")
    print("\n[IDEA] Your model.pkl is now ready for production monitoring!")


if __name__ == "__main__":
    main()