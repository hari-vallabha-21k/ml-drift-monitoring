"""
Dashboard Launcher for ModelGuard
Automatically checks prerequisites and launches Streamlit
"""

import subprocess
import sys
from pathlib import Path


def check_streamlit_installed():
    """Check if Streamlit is installed"""
    try:
        import streamlit
        return True
    except ImportError:
        return False


def check_plotly_installed():
    """Check if Plotly is installed"""
    try:
        import plotly
        return True
    except ImportError:
        return False


def install_requirements():
    """Install dashboard requirements"""
    print("📦 Installing dashboard requirements...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "-r", "requirements_dashboard.txt"
        ])
        print("✅ Requirements installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install requirements")
        return False


def check_data_files():
    """Check if monitoring data exists"""
    
    required_files = {
        'Baseline statistics': 'storage/baseline_stats.json',
        'Drift summary': 'storage/drift_reports/drift_summary.json',
        'Confidence summary': 'storage/confidence_reports/confidence_summary.json',
        'Decision report': 'storage/decision_report.json'
    }
    
    print("\n🔍 Checking for monitoring data...")
    
    all_present = True
    
    for name, path in required_files.items():
        exists = Path(path).exists()
        status = "✅" if exists else "❌"
        print(f"  {status} {name}")
        
        if not exists:
            all_present = False
    
    return all_present


def launch_dashboard():
    """Launch Streamlit dashboard"""
    
    print("\n" + "=" * 70)
    print("🚀 MODELGUARD DASHBOARD LAUNCHER")
    print("=" * 70)
    
    # Check if app.py exists
    if not Path('dashboard/app.py').exists():
        print("\n❌ Error: dashboard/app.py not found!")
        print("   Please ensure the dashboard file is in the correct location.")
        return False
    
    # Check dependencies
    print("\n📦 Checking dependencies...")
    
    streamlit_ok = check_streamlit_installed()
    plotly_ok = check_plotly_installed()
    
    if not streamlit_ok or not plotly_ok:
        print("⚠️  Missing dependencies detected!")
        
        if Path('requirements_dashboard.txt').exists():
            response = input("\n📥 Install missing dependencies? (y/n): ")
            if response.lower() == 'y':
                if not install_requirements():
                    return False
            else:
                print("❌ Cannot launch dashboard without dependencies")
                return False
        else:
            print("❌ requirements_dashboard.txt not found!")
            print("   Please install manually: pip install streamlit plotly")
            return False
    else:
        print("✅ All dependencies installed")
    
    # Check monitoring data
    if not check_data_files():
        print("\n⚠️  Warning: Some monitoring data files are missing!")
        print("   Please run the monitoring pipeline first:")
        print("   python run_complete_pipeline.py")
        
        response = input("\n🤔 Launch dashboard anyway? (y/n): ")
        if response.lower() != 'y':
            print("❌ Dashboard launch cancelled")
            return False
    else:
        print("✅ All monitoring data present")
    
    # Launch Streamlit
    print("\n" + "=" * 70)
    print("🎨 LAUNCHING DASHBOARD...")
    print("=" * 70)
    print("\n📊 Dashboard will open in your browser")
    print("🔗 URL: http://localhost:8501")
    print("\n⚠️  Press Ctrl+C to stop the dashboard\n")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            "dashboard/app.py",
            "--server.port=8501",
            "--server.headless=true"
        ])
    except KeyboardInterrupt:
        print("\n\n✅ Dashboard stopped")
        return True
    except Exception as e:
        print(f"\n❌ Error launching dashboard: {e}")
        return False
    
    return True


def main():
    """Main launcher"""
    
    try:
        success = launch_dashboard()
        
        if success:
            print("\n" + "=" * 70)
            print("✅ Dashboard session ended successfully")
            print("=" * 70)
        else:
            print("\n" + "=" * 70)
            print("❌ Dashboard launch failed")
            print("=" * 70)
            print("\n💡 Troubleshooting:")
            print("   1. Install dependencies: pip install -r requirements_dashboard.txt")
            print("   2. Run monitoring: python run_complete_pipeline.py")
            print("   3. Check file locations: dashboard/app.py should exist")
            
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


if __name__ == "__main__":
    main()