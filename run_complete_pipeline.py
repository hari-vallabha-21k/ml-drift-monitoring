import subprocess
import sys
from pathlib import Path
from datetime import datetime
import time


class PipelineRunner:
    def __init__(self):
        self.results = {}
        self.start_time = None
        
    def print_header(self, title: str, phase: str = ""):
        print("\n" + "=" * 70)
        if phase:
            print(f"🚀 {phase}: {title}")
        else:
            print(f"🚀 {title}")
        print("=" * 70)
    
    def run_script(self, script_path: str, description: str, phase: str) -> bool:
        """Run a Python script and capture results"""
        
        self.print_header(description, phase)
        
        if not Path(script_path).exists():
            print(f"❌ ERROR: Script not found: {script_path}")
            print(f"   Please ensure the file exists before running.")
            return False
        
        script_start = time.time()
        
        try:
            result = subprocess.run(
                [sys.executable, script_path],
                check=True,
                capture_output=False,
                text=True
            )
            
            elapsed = time.time() - script_start
            print(f"\n✅ {description} completed in {elapsed:.1f}s")
            
            self.results[description] = {
                'status': 'SUCCESS',
                'elapsed': elapsed
            }
            return True
            
        except subprocess.CalledProcessError as e:
            elapsed = time.time() - script_start
            print(f"\n❌ {description} failed after {elapsed:.1f}s")
            print(f"   Error: {e}")
            
            self.results[description] = {
                'status': 'FAILED',
                'elapsed': elapsed,
                'error': str(e)
            }
            return False
        
        except KeyboardInterrupt:
            print(f"\n\n⚠️  Pipeline interrupted by user")
            return False
    
    def verify_prerequisites(self) -> bool:
        print("\n" + "=" * 70)
        print("🔍 VERIFYING PREREQUISITES")
        print("=" * 70)
        
        required_items = {
            'Training data': 'data/train.csv',
            'Trained model': 'model/model.pkl',
            'Production batches': 'data/production',
            'Prediction logs': 'data/production/logs',
            'Baseline script': 'monitoring/baseline.py',
            'Drift detection script': 'monitoring/drift_detection.py',
            'Confidence monitor script': 'monitoring/confidence_monitor.py',
            'Decision engine script': 'monitoring/decision_engine.py'
        }
        
        all_present = True
        
        for name, path in required_items.items():
            exists = Path(path).exists()
            status = "✅" if exists else "❌"
            print(f"  {status} {name}: {path}")
            
            if not exists:
                all_present = False
        
        if not all_present:
            print("\n⚠️  Some required files are missing!")
            print("   Please run the earlier phases first:")
            print("   1. python train_model.py")
            print("   2. python data/production_simulator.py")
            print("   3. python utils/data_logger.py")
            return False
        
        print("\n✅ All prerequisites satisfied!")
        return True
    
    def run_full_pipeline(self):
        self.start_time = time.time()
        
        print("\n" + "=" * 70)
        print("🎯 MODELGUARD COMPLETE MONITORING PIPELINE")
        print("=" * 70)
        print(f"\nStarted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("\nThis pipeline will run:")
        print("  Phase 3.1: Baseline Generation")
        print("  Phase 3.2: Drift Detection")
        print("  Phase 3.3: Confidence Monitoring")
        print("  Phase 3.4: Decision Engine")
        
        # Verify prerequisites
        if not self.verify_prerequisites():
            print("\n❌ Pipeline aborted due to missing prerequisites")
            return False
        
        print("\n⏱️  Estimated time: 2-5 minutes")
        
        try:
            input("\n👉 Press Enter to start the pipeline (or Ctrl+C to cancel)...")
        except KeyboardInterrupt:
            print("\n\n❌ Pipeline cancelled by user")
            return False
        
        # Define pipeline steps
        pipeline_steps = [
            {
                'script': 'monitoring/baseline.py',
                'description': 'Baseline Generation',
                'phase': 'PHASE 3.1'
            },
            {
                'script': 'monitoring/drift_detection.py',
                'description': 'Drift Detection',
                'phase': 'PHASE 3.2'
            },
            {
                'script': 'monitoring/confidence_monitor.py',
                'description': 'Confidence Monitoring',
                'phase': 'PHASE 3.3'
            },
            {
                'script': 'monitoring/decision_engine.py',
                'description': 'Decision Engine',
                'phase': 'PHASE 3.4'
            }
        ]
        
        # Execute each step
        for step in pipeline_steps:
            success = self.run_script(
                step['script'],
                step['description'],
                step['phase']
            )
            
            if not success:
                print(f"\n❌ Pipeline failed at: {step['description']}")
                self.print_summary(failed_at=step['description'])
                return False
            
            # Brief pause between steps
            time.sleep(0.5)
        
        # All steps completed
        self.print_summary(failed_at=None)
        return True
    
    def print_summary(self, failed_at: str = None):
        total_elapsed = time.time() - self.start_time
        
        print("\n" + "=" * 70)
        print("📊 PIPELINE EXECUTION SUMMARY")
        print("=" * 70)
        
        # Status of each step
        for description, result in self.results.items():
            status_emoji = "✅" if result['status'] == 'SUCCESS' else "❌"
            print(f"\n{status_emoji} {description}")
            print(f"   Status: {result['status']}")
            print(f"   Time: {result['elapsed']:.1f}s")
            
            if 'error' in result:
                print(f"   Error: {result['error']}")
        
        # Overall summary
        print("\n" + "-" * 70)
        print(f"Total execution time: {total_elapsed:.1f}s")
        
        if failed_at:
            print(f"\n❌ PIPELINE FAILED at: {failed_at}")
            print("   Please check the error messages above and fix the issues.")
        else:
            print("\n🎉 PIPELINE COMPLETED SUCCESSFULLY!")
            print("\n📁 Generated Outputs:")
            print("   • storage/baseline_stats.json")
            print("   • storage/drift_reports/ (16 files)")
            print("   • storage/confidence_reports/ (16 files)")
            print("   • storage/decision_report.json")
            
            print("\n🔍 Next Steps:")
            print("   1. Review decision_report.json for retraining recommendation")
            print("   2. Check drift_summary.json for top drifting features")
            print("   3. Review confidence_summary.json for decay insights")
            print("   4. Build the dashboard: python dashboard/app.py (Phase 5)")
        
        print("=" * 70)
    
    def verify_outputs(self):
        print("\n" + "=" * 70)
        print("🔍 VERIFYING PIPELINE OUTPUTS")
        print("=" * 70)
        
        expected_outputs = {
            'Baseline statistics': 'storage/baseline_stats.json',
            'Drift summary': 'storage/drift_reports/drift_summary.json',
            'Confidence summary': 'storage/confidence_reports/confidence_summary.json',
            'Decision report': 'storage/decision_report.json'
        }
        
        all_present = True
        
        for name, path in expected_outputs.items():
            exists = Path(path).exists()
            status = "✅" if exists else "❌"
            print(f"  {status} {name}: {path}")
            
            if not exists:
                all_present = False
        
        # Check for batch reports
        drift_reports = list(Path('storage/drift_reports').glob('drift_report_*.json'))
        conf_reports = list(Path('storage/confidence_reports').glob('confidence_report_*.json'))
        
        print(f"\n  ✅ Drift batch reports: {len(drift_reports)} files")
        print(f"  ✅ Confidence batch reports: {len(conf_reports)} files")
        
        if all_present:
            print("\n✅ All outputs verified successfully!")
        else:
            print("\n⚠️  Some outputs are missing. Check for errors above.")
        
        return all_present


def main():
    runner = PipelineRunner()
    
    # Run the complete pipeline
    success = runner.run_full_pipeline()
    
    if success:
        # Verify outputs
        runner.verify_outputs()
        
        print("\n" + "=" * 70)
        print("🎉 SUCCESS! YOUR MONITORING SYSTEM IS READY!")
        print("=" * 70)
        print("\n💡 What you've built:")
        print("   ✅ Statistical drift detection (PSI + KS tests)")
        print("   ✅ Confidence decay monitoring")
        print("   ✅ Intelligent retraining recommendations")
        print("   ✅ Production-grade monitoring reports")
        
        print("\n📊 View your results:")
        print("   cat storage/decision_report.json")
        
        print("\n🚀 Next: Build the interactive dashboard!")
        print("   Ready to visualize your monitoring data?")
        print("   Just say: 'build the dashboard'")
        print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
        print("=" * 70)