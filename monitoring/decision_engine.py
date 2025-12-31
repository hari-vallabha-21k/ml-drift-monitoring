
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import warnings
import sys
warnings.filterwarnings('ignore')

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent


class DecisionEngine:
    
    DECISION_RULES = {
        'drift_based': {
            'monitor': {'avg_psi': 0.1, 'drift_rate': 0.2},
            'partial_retrain': {'avg_psi': 0.2, 'drift_rate': 0.4},
            'full_retrain': {'avg_psi': 0.3, 'drift_rate': 0.6}
        },
        'confidence_based': {
            'monitor': {'decay_percent': 5, 'low_conf_rate': 0.15},
            'partial_retrain': {'decay_percent': 10, 'low_conf_rate': 0.25},
            'full_retrain': {'decay_percent': 15, 'low_conf_rate': 0.35}
        }
    }
    
    def __init__(self, drift_reports_dir: str = None,
                 confidence_reports_dir: str = None):
        if drift_reports_dir is None:
            drift_reports_dir = str(PROJECT_ROOT / 'storage' / 'drift_reports')
        if confidence_reports_dir is None:
            confidence_reports_dir = str(PROJECT_ROOT / 'storage' / 'confidence_reports')
        
        self.drift_reports_dir = Path(drift_reports_dir)
        self.confidence_reports_dir = Path(confidence_reports_dir)
        
        drift_summary_path = str(Path(drift_reports_dir) / 'drift_summary.json')
        confidence_summary_path = str(Path(confidence_reports_dir) / 'confidence_summary.json')
        
        self.drift_summary = self._load_json(drift_summary_path)
        self.confidence_summary = self._load_json(confidence_summary_path)
        
        print("[OK] Decision engine initialized")
        print(f"   Loaded drift data for {self.drift_summary['total_batches']} batches")
        print(f"   Loaded confidence data for {self.confidence_summary['total_batches']} batches")
    
    def _load_json(self, filepath: str) -> Dict:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def evaluate_drift_severity(self, batch_name: str = None) -> Dict:
        if batch_name:
            report_path = self.drift_reports_dir / f'drift_report_{batch_name}.json'
            batch_report = self._load_json(str(report_path))
            
            avg_psi = batch_report['average_psi_score']
            drift_rate = batch_report['drift_rate']
            severity = batch_report['overall_drift_severity']
        else:
            timeline = self.drift_summary['drift_timeline']
            latest = timeline[-1]
            avg_psi = latest['avg_psi']
            drift_rate = latest['drift_rate']
            severity = latest['severity']
        
        if avg_psi > self.DECISION_RULES['drift_based']['full_retrain']['avg_psi'] or \
           drift_rate > self.DECISION_RULES['drift_based']['full_retrain']['drift_rate']:
            decision = 'FULL_RETRAIN'
            priority = 'URGENT'
        elif avg_psi > self.DECISION_RULES['drift_based']['partial_retrain']['avg_psi'] or \
             drift_rate > self.DECISION_RULES['drift_based']['partial_retrain']['drift_rate']:
            decision = 'PARTIAL_RETRAIN'
            priority = 'HIGH'
        elif avg_psi > self.DECISION_RULES['drift_based']['monitor']['avg_psi']:
            decision = 'MONITOR'
            priority = 'MEDIUM'
        else:
            decision = 'NO_ACTION'
            priority = 'LOW'
        
        return {
            'metric_type': 'drift',
            'avg_psi': avg_psi,
            'drift_rate': drift_rate,
            'severity': severity,
            'decision': decision,
            'priority': priority
        }
    
    def evaluate_confidence_decay(self, batch_name: str = None) -> Dict:
        if batch_name:
            report_path = self.confidence_reports_dir / f'confidence_report_{batch_name}.json'
            batch_report = self._load_json(str(report_path))
            
            decay_percent = abs(batch_report['confidence_drop_percent'])
            low_conf_rate = batch_report['distribution']['low_confidence_rate']
            severity = batch_report['overall_severity']
        else:
            trend = self.confidence_summary['confidence_trend']
            decay_percent = abs(trend['total_decay_percent'])
            
            timeline = self.confidence_summary['confidence_timeline']
            low_conf_rate = timeline[-1]['low_conf_rate']
            
            if decay_percent > 15 or low_conf_rate > 0.35:
                severity = 'HIGH'
            elif decay_percent > 10 or low_conf_rate > 0.25:
                severity = 'MEDIUM'
            else:
                severity = 'LOW'
        
        if decay_percent > self.DECISION_RULES['confidence_based']['full_retrain']['decay_percent'] or \
           low_conf_rate > self.DECISION_RULES['confidence_based']['full_retrain']['low_conf_rate']:
            decision = 'FULL_RETRAIN'
            priority = 'URGENT'
        elif decay_percent > self.DECISION_RULES['confidence_based']['partial_retrain']['decay_percent'] or \
             low_conf_rate > self.DECISION_RULES['confidence_based']['partial_retrain']['low_conf_rate']:
            decision = 'PARTIAL_RETRAIN'
            priority = 'HIGH'
        elif decay_percent > self.DECISION_RULES['confidence_based']['monitor']['decay_percent']:
            decision = 'MONITOR'
            priority = 'MEDIUM'
        else:
            decision = 'NO_ACTION'
            priority = 'LOW'
        
        return {
            'metric_type': 'confidence',
            'decay_percent': decay_percent,
            'low_conf_rate': low_conf_rate,
            'severity': severity,
            'decision': decision,
            'priority': priority
        }
    
    def make_final_decision(self) -> Dict:
        drift_eval = self.evaluate_drift_severity()
        confidence_eval = self.evaluate_confidence_decay()
        
        priority_scores = {
            'URGENT': 4,
            'HIGH': 3,
            'MEDIUM': 2,
            'LOW': 1
        }
        
        drift_priority = priority_scores[drift_eval['priority']]
        conf_priority = priority_scores[confidence_eval['priority']]
        
        max_priority = max(drift_priority, conf_priority)
        
        if max_priority >= priority_scores['URGENT']:
            final_decision = 'FULL_RETRAIN'
            final_priority = 'URGENT'
        elif max_priority >= priority_scores['HIGH']:
            final_decision = 'PARTIAL_RETRAIN'
            final_priority = 'HIGH'
        elif max_priority >= priority_scores['MEDIUM']:
            final_decision = 'MONITOR'
            final_priority = 'MEDIUM'
        else:
            final_decision = 'NO_ACTION'
            final_priority = 'LOW'
        
        explanation = self._generate_explanation(
            drift_eval, confidence_eval, final_decision
        )
        
        root_causes = self._identify_root_causes(drift_eval, confidence_eval)
        
        action_items = self._generate_action_items(
            final_decision, root_causes, drift_eval, confidence_eval
        )
        
        return {
            'timestamp': datetime.now().isoformat(),
            'final_decision': final_decision,
            'priority': final_priority,
            'drift_evaluation': drift_eval,
            'confidence_evaluation': confidence_eval,
            'explanation': explanation,
            'root_causes': root_causes,
            'action_items': action_items,
            'estimated_impact': self._estimate_impact(final_decision)
        }
    
    def _generate_explanation(self, drift_eval: Dict, 
                             confidence_eval: Dict, decision: str) -> str:
        
        explanations = []
        
        if drift_eval['severity'] in ['HIGH', 'MEDIUM']:
            explanations.append(
                f"Feature drift detected: {drift_eval['drift_rate']:.1%} of features "
                f"show significant drift (PSI: {drift_eval['avg_psi']:.3f})"
            )
        
        if confidence_eval['severity'] in ['HIGH', 'MEDIUM']:
            explanations.append(
                f"Model confidence has degraded by {confidence_eval['decay_percent']:.1f}% "
                f"with {confidence_eval['low_conf_rate']:.1%} low-confidence predictions"
            )
        
        if not explanations:
            return "Model performance is stable. No immediate action required."
        
        decision_text = {
            'FULL_RETRAIN': "Full model retraining is recommended to restore performance.",
            'PARTIAL_RETRAIN': "Partial retraining on recent data may address the issues.",
            'MONITOR': "Continue monitoring closely. Consider retraining if degradation continues.",
            'NO_ACTION': "Continue normal monitoring procedures."
        }
        
        explanation = " ".join(explanations) + " " + decision_text[decision]
        return explanation
    
    def _identify_root_causes(self, drift_eval: Dict, confidence_eval: Dict) -> List[str]:
        
        root_causes = []
        
        top_features = self.drift_summary.get('top_drifting_features', [])
        if top_features:
            feature_names = [f['feature'] for f in top_features[:3]]
            root_causes.append(
                f"Primary drift in features: {', '.join(feature_names)}"
            )
        
        if confidence_eval['low_conf_rate'] > 0.25:
            root_causes.append(
                "High rate of uncertain predictions indicates model confusion"
            )
        
        if drift_eval['drift_rate'] > 0.5:
            root_causes.append(
                "Widespread feature drift suggests significant data distribution shift"
            )
        
        return root_causes if root_causes else ["No critical issues detected"]
    
    def _generate_action_items(self, decision: str, root_causes: List[str],
                               drift_eval: Dict, confidence_eval: Dict) -> List[str]:
        
        actions = []
        
        if decision == 'FULL_RETRAIN':
            actions.append("1. Collect recent production data (last 2-4 weeks)")
            actions.append("2. Validate data quality and remove outliers")
            actions.append("3. Retrain model with combined training + production data")
            actions.append("4. Perform A/B test: new model vs current model")
            actions.append("5. Monitor new model performance for 1-2 weeks before full deployment")
        
        elif decision == 'PARTIAL_RETRAIN':
            actions.append("1. Collect recent production data (last 1-2 weeks)")
            actions.append("2. Fine-tune model on recent data only")
            actions.append("3. Test on validation set and compare metrics")
            actions.append("4. Deploy if metrics improve, otherwise continue monitoring")
        
        elif decision == 'MONITOR':
            actions.append("1. Increase monitoring frequency to daily")
            actions.append("2. Set up automated alerts for drift thresholds")
            actions.append("3. Investigate specific features showing drift")
            actions.append("4. Prepare retraining pipeline in case degradation accelerates")
        
        else:  # NO_ACTION
            actions.append("1. Continue weekly monitoring")
            actions.append("2. Review model performance dashboard regularly")
            actions.append("3. Maintain current deployment")
        
        if "Primary drift in features" in str(root_causes):
            actions.append("[WARN] Focus retraining on drifted features identified above")
        
        return actions
    
    def _estimate_impact(self, decision: str) -> Dict:
        
        impact_map = {
            'FULL_RETRAIN': {
                'effort': 'HIGH',
                'time_estimate': '3-5 days',
                'risk': 'MEDIUM',
                'benefit': 'Restore model performance to baseline levels'
            },
            'PARTIAL_RETRAIN': {
                'effort': 'MEDIUM',
                'time_estimate': '1-2 days',
                'risk': 'LOW',
                'benefit': 'Incremental performance improvement'
            },
            'MONITOR': {
                'effort': 'LOW',
                'time_estimate': 'Ongoing',
                'risk': 'MEDIUM (if not acted upon)',
                'benefit': 'Early detection of further degradation'
            },
            'NO_ACTION': {
                'effort': 'MINIMAL',
                'time_estimate': 'N/A',
                'risk': 'LOW',
                'benefit': 'Maintain stable operations'
            }
        }
        
        return impact_map[decision]
    
    def save_decision_report(self, decision: Dict, 
                            output_path: str = 'storage/decision_report.json'):
        
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(decision, f, indent=2)
        
        print(f"[FILE] Decision report saved: {output_path}")
    
    def print_decision_summary(self, decision: Dict):
        
        print("\n" + "=" * 70)
        print("[TARGET] MODELGUARD DECISION REPORT")
        print("=" * 70)
        
        priority_emoji = {
            'URGENT': '[URGENT]',
            'HIGH': '[HIGH]',
            'MEDIUM': '⚡',
            'LOW': '✅'
        }
        emoji = priority_emoji.get(decision['priority'], '❓')
        
        print(f"\n{emoji} DECISION: {decision['final_decision']}")
        print(f"   Priority: {decision['priority']}")
        print(f"   Generated: {decision['timestamp']}")
        
        print(f"\n[EXPLAIN] EXPLANATION:")
        print(f"   {decision['explanation']}")
        
        print(f"\n[METRICS] KEY METRICS:")
        drift = decision['drift_evaluation']
        conf = decision['confidence_evaluation']
        print(f"   - Feature Drift: PSI={drift['avg_psi']:.3f}, "
              f"{drift['drift_rate']:.1%} features affected")
        print(f"   - Confidence Decay: {conf['decay_percent']:.1f}%, "
              f"{conf['low_conf_rate']:.1%} low-confidence rate")
        
        print(f"\n[CAUSES] ROOT CAUSES:")
        for cause in decision['root_causes']:
            print(f"   - {cause}")
        
        print(f"\n[ACTIONS] RECOMMENDED ACTIONS:")
        for action in decision['action_items']:
            print(f"   {action}")
        
        impact = decision['estimated_impact']
        print(f"\n[IMPACT] ESTIMATED IMPACT:")
        print(f"   - Effort: {impact['effort']}")
        print(f"   - Time: {impact['time_estimate']}")
        print(f"   - Risk: {impact['risk']}")
        print(f"   - Benefit: {impact['benefit']}")
        
        print("\n" + "=" * 70)


def main():
    print("=" * 70)
    print("[DECISION] MODELGUARD DECISION ENGINE")
    print("=" * 70)
    
    drift_reports_dir = str(PROJECT_ROOT / 'storage' / 'drift_reports')
    confidence_reports_dir = str(PROJECT_ROOT / 'storage' / 'confidence_reports')
    
    engine = DecisionEngine(
        drift_reports_dir=drift_reports_dir,
        confidence_reports_dir=confidence_reports_dir
    )
    
    decision = engine.make_final_decision()
    
    engine.save_decision_report(decision)
    
    engine.print_decision_summary(decision)
    
    print("\n[OK] DECISION ENGINE COMPLETE")
    print("[NEXT] Run drift detection and monitoring pipeline")


if __name__ == "__main__":
    main()