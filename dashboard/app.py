import streamlit as st
import pandas as pd
import numpy as np
import json
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

st.set_page_config(
    page_title="ModelGuard Dashboard",
    page_icon="[SHIELD]",
    layout="wide",
    initial_sidebar_state="expanded"
)


class DashboardData:
    def __init__(self):
        self.baseline = self.load_json(str(PROJECT_ROOT / 'storage' / 'baseline_stats.json'))
        self.drift_summary = self.load_json(str(PROJECT_ROOT / 'storage' / 'drift_reports' / 'drift_summary.json'))
        self.confidence_summary = self.load_json(str(PROJECT_ROOT / 'storage' / 'confidence_reports' / 'confidence_summary.json'))
        self.decision = self.load_json(str(PROJECT_ROOT / 'storage' / 'decision_report.json'))
        
    def load_json(self, path: str):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            st.error(f"[ERROR] File not found: {path}")
            st.info("Please run the monitoring pipeline first:\n```python run_complete_pipeline.py```")
            st.stop()
            return None
    
    def get_drift_timeline_df(self) -> pd.DataFrame:
        timeline = self.drift_summary['drift_timeline']
        df = pd.DataFrame(timeline)
        df['date'] = pd.to_datetime(df['date'])
        return df
    
    def get_confidence_timeline_df(self) -> pd.DataFrame:
        timeline = self.confidence_summary['confidence_timeline']
        df = pd.DataFrame(timeline)
        df['date'] = pd.to_datetime(df['date'])
        return df
    
    def get_feature_drift_details(self, batch_name: str = None):
        if batch_name is None:
            timeline = self.drift_summary['drift_timeline']
            batch_name = timeline[-1]['batch']
        
        report_path = str(PROJECT_ROOT / 'storage' / 'drift_reports' / f'drift_report_{batch_name}.json')
        return self.load_json(report_path)


def render_header():
    st.markdown("""
        <style>
        .big-font {
            font-size: 48px !important;
            font-weight: bold;
            color: #1f77b4;
        }
        .subtitle {
            font-size: 18px;
            color: #666;
            margin-top: -20px;
        }
        </style>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown('<p class="big-font">[SHIELD] ModelGuard</p>', unsafe_allow_html=True)
        st.markdown('<p class="subtitle">Production Model Drift Monitoring System</p>', unsafe_allow_html=True)
    
    with col2:
        st.metric("Status", "[ACTIVE]", "Monitoring")


def render_overview_metrics(data: DashboardData):
    st.markdown("### [DATA] Model Health Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Overall decision
    decision_emoji = {
        'NO_ACTION': '[OK]',
        'MONITOR': '[MONITOR]',
        'PARTIAL_RETRAIN': '[WARN]',
        'FULL_RETRAIN': '[URGENT]'
    }
    
    decision = data.decision['final_decision']
    priority = data.decision['priority']
    
    with col1:
        emoji = decision_emoji.get(decision, '[INFO]')
        st.metric(
            "Decision",
            f"{emoji} {decision.replace('_', ' ')}",
            f"Priority: {priority}"
        )
    
    # Drift metrics
    latest_drift = data.drift_summary['drift_timeline'][-1]
    
    with col2:
        drift_color = "[OK]" if latest_drift['severity'] == 'LOW' else "[WARN]" if latest_drift['severity'] == 'MEDIUM' else "[HIGH]"
        st.metric(
            "Feature Drift",
            f"{drift_color} {latest_drift['severity']}",
            f"PSI: {latest_drift['avg_psi']:.3f}"
        )
    
    # Confidence metrics
    conf_trend = data.confidence_summary['confidence_trend']
    
    with col3:
        decay = conf_trend['total_decay_percent']
        st.metric(
            "Confidence Decay",
            f"{conf_trend['final_confidence']:.3f}",
            f"{decay:.1f}%",
            delta_color="inverse"
        )
    
    # Batches analyzed
    with col4:
        total_batches = data.drift_summary['total_batches']
        high_drift = data.drift_summary['batches_with_high_drift']
        st.metric(
            "Batches Analyzed",
            total_batches,
            f"{high_drift} with HIGH drift"
        )


def render_drift_timeline(data: DashboardData):
    st.markdown("### [CHART] Drift Evolution Over Time")
    
    df = data.get_drift_timeline_df()
    
    # Create plotly figure
    fig = go.Figure()
    
    # Add PSI line
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['avg_psi'],
        mode='lines+markers',
        name='Average PSI',
        line=dict(color='#1f77b4', width=3),
        marker=dict(size=8)
    ))
    
    # Add severity zones
    fig.add_hrect(y0=0, y1=0.1, fillcolor="green", opacity=0.1, line_width=0, annotation_text="LOW", annotation_position="right")
    fig.add_hrect(y0=0.1, y1=0.2, fillcolor="yellow", opacity=0.1, line_width=0, annotation_text="MEDIUM", annotation_position="right")
    fig.add_hrect(y0=0.2, y1=df['avg_psi'].max()*1.1, fillcolor="red", opacity=0.1, line_width=0, annotation_text="HIGH", annotation_position="right")
    
    fig.update_layout(
        title="Population Stability Index (PSI) Over Time",
        xaxis_title="Date",
        yaxis_title="Average PSI Score",
        hovermode='x unified',
        height=400,
        showlegend=True
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add drift rate
    col1, col2 = st.columns(2)
    
    with col1:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=df['date'],
            y=df['drift_rate'] * 100,
            mode='lines+markers',
            name='Drift Rate',
            line=dict(color='#ff7f0e', width=2),
            fill='tozeroy'
        ))
        
        fig2.update_layout(
            title="Percentage of Features with Drift",
            xaxis_title="Date",
            yaxis_title="Drift Rate (%)",
            height=300
        )
        
        st.plotly_chart(fig2, use_container_width=True)
    
    with col2:
        # Severity distribution
        severity_counts = df['severity'].value_counts()
        
        fig3 = go.Figure(data=[go.Pie(
            labels=severity_counts.index,
            values=severity_counts.values,
            marker=dict(colors=['#2ecc71', '#f39c12', '#e74c3c']),
            hole=0.4
        )])
        
        fig3.update_layout(
            title="Drift Severity Distribution",
            height=300
        )
        
        st.plotly_chart(fig3, use_container_width=True)


def render_confidence_timeline(data: DashboardData):
    st.markdown("### [DECLINE] Model Confidence Decay")
    
    df = data.get_confidence_timeline_df()
    baseline = data.confidence_summary['baseline_confidence']
    
    # Create figure
    fig = go.Figure()
    
    # Baseline line
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=[baseline] * len(df),
        mode='lines',
        name='Baseline Confidence',
        line=dict(color='green', width=2, dash='dash')
    ))
    
    # Actual confidence
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['confidence'],
        mode='lines+markers',
        name='Current Confidence',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=8)
    ))
    
    fig.update_layout(
        title="Confidence Score Trend",
        xaxis_title="Date",
        yaxis_title="Confidence Score",
        hovermode='x unified',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Low confidence rate
    col1, col2 = st.columns(2)
    
    with col1:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=df['date'],
            y=df['low_conf_rate'] * 100,
            mode='lines+markers',
            name='Low Confidence Rate',
            line=dict(color='#e74c3c', width=2),
            fill='tozeroy'
        ))
        
        fig2.update_layout(
            title="Low Confidence Prediction Rate (%)",
            xaxis_title="Date",
            yaxis_title="Rate (%)",
            height=300
        )
        
        st.plotly_chart(fig2, use_container_width=True)
    
    with col2:
        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            x=df['date'],
            y=df['drop_percent'],
            mode='lines+markers',
            name='Confidence Drop',
            line=dict(color='#9b59b6', width=2),
            fill='tozeroy'
        ))
        
        fig3.update_layout(
            title="Confidence Drop from Baseline (%)",
            xaxis_title="Date",
            yaxis_title="Drop (%)",
            height=300
        )
        
        st.plotly_chart(fig3, use_container_width=True)


def render_feature_analysis(data: DashboardData):
    st.markdown("### [SEARCH] Feature-Level Drift Analysis")
    
    # Top drifting features
    top_features = data.drift_summary['top_drifting_features']
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Bar chart of top drifting features
        feature_names = [f['feature'] for f in top_features]
        psi_scores = [f['avg_psi'] for f in top_features]
        
        fig = go.Figure(data=[
            go.Bar(
                x=psi_scores,
                y=feature_names,
                orientation='h',
                marker=dict(
                    color=psi_scores,
                    colorscale='RdYlGn_r',
                    showscale=True,
                    colorbar=dict(title="PSI Score")
                )
            )
        ])
        
        fig.update_layout(
            title="Top 5 Drifting Features",
            xaxis_title="Average PSI Score",
            yaxis_title="Feature",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### [PIN] Feature Insights")
        
        for feature in top_features[:3]:
            with st.expander(f"[HIGH] {feature['feature']}", expanded=True):
                st.metric("Average PSI", f"{feature['avg_psi']:.3f}")
                
                if feature['avg_psi'] > 0.2:
                    st.warning("[WARN] HIGH drift detected")
                elif feature['avg_psi'] > 0.1:
                    st.info("[WARN] MEDIUM drift detected")
                else:
                    st.success("[OK] LOW drift")


def render_decision_panel(data: DashboardData):
    st.markdown("### [TARGET] Decision & Recommendations"))
    
    decision = data.decision
    
    # Decision card
    decision_colors = {
        'NO_ACTION': 'green',
        'MONITOR': 'blue',
        'PARTIAL_RETRAIN': 'orange',
        'FULL_RETRAIN': 'red'
    }
    
    color = decision_colors.get(decision['final_decision'], 'gray')
    
    st.markdown(f"""
    <div style="background-color: {color}; padding: 20px; border-radius: 10px; color: white;">
        <h2 style="margin: 0;">Decision: {decision['final_decision'].replace('_', ' ')}</h2>
        <h4 style="margin: 5px 0;">Priority: {decision['priority']}</h4>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Explanation
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("#### [NOTE] Explanation")
        st.info(decision['explanation'])
        
        st.markdown("#### [SEARCH] Root Causes")
        for cause in decision['root_causes']:
            st.markdown(f"- {cause}")
    
    with col2:
        st.markdown("#### [DATA] Key Metrics")
        
        drift_eval = decision['drift_evaluation']
        conf_eval = decision['confidence_evaluation']
        
        st.metric("Drift PSI", f"{drift_eval['avg_psi']:.3f}")
        st.metric("Drift Rate", f"{drift_eval['drift_rate']:.1%}")
        st.metric("Confidence Decay", f"{conf_eval['decay_percent']:.1f}%")
        st.metric("Low Conf Rate", f"{conf_eval['low_conf_rate']:.1%}")
    
    # Action items
    st.markdown("#### [OK] Recommended Actions")
    
    for i, action in enumerate(decision['action_items'], 1):
        st.markdown(f"{action}")
    
    # Impact estimation
    st.markdown("#### [BRIEFCASE] Estimated Impact")
    
    impact = decision['estimated_impact']
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Effort", impact['effort'])
    with col2:
        st.metric("Time", impact['time_estimate'])
    with col3:
        st.metric("Risk", impact['risk'])
    with col4:
        st.info(impact['benefit'])


def render_sidebar(data: DashboardData):
    st.sidebar.markdown("## [SHIELD] ModelGuard"))
    st.sidebar.markdown("---")
    
    # Model info
    st.sidebar.markdown("### [DATA] Model Information")
    
    metadata = data.baseline['metadata']
    
    st.sidebar.metric("Training Samples", f"{metadata['train_data_size']:,}")
    st.sidebar.metric("Features", metadata['num_features'])
    st.sidebar.metric("Model Type", metadata['model_type'])
    
    st.sidebar.markdown("---")
    
    # Batch selection
    st.sidebar.markdown("### [DATE] Time Period")
    
    drift_df = data.get_drift_timeline_df()
    
    st.sidebar.info(f"**Start:** {drift_df['date'].min().strftime('%Y-%m-%d')}")
    st.sidebar.info(f"**End:** {drift_df['date'].max().strftime('%Y-%m-%d')}")
    st.sidebar.metric("Total Batches", len(drift_df))
    
    st.sidebar.markdown("---")
    
    # Quick stats
    st.sidebar.markdown("### [CHART] Quick Stats")
    
    high_drift_batches = data.drift_summary['batches_with_high_drift']
    high_conf_decay = data.confidence_summary['batches_with_high_decay']
    
    st.sidebar.metric("High Drift Batches", high_drift_batches)
    st.sidebar.metric("High Confidence Decay", high_conf_decay)
    
    st.sidebar.markdown("---")
    
    # Refresh
    if st.sidebar.button("[REFRESH] Refresh Data"):
        st.rerun()
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### [INFO] About")
    st.sidebar.info("""
    ModelGuard monitors your ML model in production to detect:
    - **Data Drift**: Changes in feature distributions
    - **Confidence Decay**: Model uncertainty increases
    - **Performance Issues**: Early warning signals
    
    Built with [HEART] for reliable ML systems.
    """)


def main():
    """Main dashboard application"""
    
    # Load data
    try:
        data = DashboardData()
    except Exception as e:
        st.error(f"[ERROR] Error loading data: {e}")
        st.info("Please ensure you have run the monitoring pipeline first.")
        st.code("python run_complete_pipeline.py")
        st.stop()
    
    # Render sidebar
    render_sidebar(data)
    
    # Render header
    render_header()
    
    st.markdown("---")
    
    # Overview metrics
    render_overview_metrics(data)
    
    st.markdown("---")
    
    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs([
        "[DATA] Drift Analysis",
        "[DECLINE] Confidence Monitoring",
        "[SEARCH] Feature Details",
        "[TARGET] Decision Report"
    ])
    
    with tab1:
        render_drift_timeline(data)
    
    with tab2:
        render_confidence_timeline(data)
    
    with tab3:
        render_feature_analysis(data)
    
    with tab4:
        render_decision_panel(data)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 20px;">
        <p>ModelGuard Dashboard | Last Updated: {}</p>
        <p>Production Model Drift Monitoring System</p>
    </div>
    """.format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')), unsafe_allow_html=True)


if __name__ == "__main__":
    main()