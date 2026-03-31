"""
FixIT AI — app.py
Gradio multi-tab UI for the IT Incident Resolution Suggestion Engine.
Communicates with FastAPI backend via httpx on port 8000.
"""

import httpx
import gradio as gr
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

API_BASE = "http://127.0.0.1:8000"
TIMEOUT = 60.0

# === Application Constants ===
APP_NAMES = [
    "PaymentService", "BillingService", "AuthService", "DeploymentEngine",
    "DataPipeline", "ReportingService", "NotificationService",
    "InventoryService", "UserManagement", "IntegrationHub"
]
FAILED_STEPS = [
    "Job Processing", "Deployment", "Integration", "DB Migration",
    "API Timeout", "Queue Processing", "Authentication"
]


# === Custom CSS for polished dark theme ===
CUSTOM_CSS = """
/* Global */
.gradio-container {
    max-width: 1200px !important;
    margin: 0 auto !important;
    font-family: 'Inter', 'Segoe UI', sans-serif !important;
}

/* Header */
.app-header {
    text-align: center;
    padding: 20px 0 10px 0;
    border-bottom: 2px solid #3b82f6;
    margin-bottom: 16px;
}
.app-header h1 {
    font-size: 2rem !important;
    background: linear-gradient(135deg, #3b82f6, #8b5cf6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0 !important;
}
.app-header p {
    color: #94a3b8 !important;
    font-size: 0.95rem !important;
    margin-top: 4px !important;
}

/* Result Cards */
.result-card {
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 12px;
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.result-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 20px rgba(59, 130, 246, 0.15);
}
.result-card .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
}
.badge-high { 
    background: #22c55e; color: #fff; padding: 3px 10px; 
    border-radius: 20px; font-size: 0.8rem; font-weight: 600; 
}
.badge-medium { 
    background: #f59e0b; color: #000; padding: 3px 10px; 
    border-radius: 20px; font-size: 0.8rem; font-weight: 600; 
}
.badge-low { 
    background: #ef4444; color: #fff; padding: 3px 10px; 
    border-radius: 20px; font-size: 0.8rem; font-weight: 600; 
}
.badge-prod {
    background: #ef4444; color: #fff; padding: 3px 10px;
    border-radius: 20px; font-size: 0.75rem; font-weight: 600;
    margin-left: 8px;
}
.similarity-score {
    font-size: 1.5rem;
    font-weight: 700;
    color: #3b82f6;
}

/* AI Suggestion Box */
.ai-suggestion-box {
    border: 2px solid #8b5cf6;
    border-radius: 12px;
    padding: 20px;
    background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
    margin-top: 16px;
}
.ai-suggestion-box h3 {
    color: #a78bfa !important;
    margin-top: 0 !important;
}

/* Alert Box */
.alert-box {
    background: #451a03;
    border: 1px solid #f59e0b;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    color: #fbbf24;
    font-size: 0.9rem;
}

/* Status badges */
.status-resolved { color: #22c55e; font-weight: 600; }
.status-unresolved { color: #ef4444; font-weight: 600; }

/* Analytics section */
.analytics-card {
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 16px;
    background: #1e293b;
}

/* Feedback buttons */
.feedback-row {
    display: flex;
    gap: 8px;
    margin-top: 12px;
}
"""


# === API Helper (sync httpx for Gradio compatibility) ===

def api_get(endpoint: str, params: dict = None) -> dict:
    """Make a GET request to the FastAPI backend."""
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.get(f"{API_BASE}{endpoint}", params=params)
            resp.raise_for_status()
            return resp.json()
    except httpx.ConnectError:
        return {"error": "Cannot connect to backend. Is FastAPI running on port 8000?"}
    except Exception as e:
        return {"error": str(e)}


def api_post(endpoint: str, json_data: dict) -> dict:
    """Make a POST request to the FastAPI backend."""
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.post(f"{API_BASE}{endpoint}", json=json_data)
            resp.raise_for_status()
            return resp.json()
    except httpx.ConnectError:
        return {"error": "Cannot connect to backend. Is FastAPI running on port 8000?"}
    except Exception as e:
        return {"error": str(e)}


def api_put(endpoint: str, json_data: dict) -> dict:
    """Make a PUT request to the FastAPI backend."""
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.put(f"{API_BASE}{endpoint}", json=json_data)
            resp.raise_for_status()
            return resp.json()
    except httpx.ConnectError:
        return {"error": "Cannot connect to backend. Is FastAPI running on port 8000?"}
    except Exception as e:
        return {"error": str(e)}


# === Formatting Helpers ===

def format_result_card(result: dict, index: int) -> str:
    """Format a single incident result as an HTML card."""
    similarity = result.get("similarity_score", 0)
    confidence = result.get("confidence", "Low Confidence")
    badge_class = "badge-high" if "High" in confidence else ("badge-medium" if "Medium" in confidence else "badge-low")
    
    env_badge = ""
    if result.get("env_badge"):
        env_badge = f' <span class="badge-prod">{result["env_badge"]}</span>'
    
    resolution = result.get("resolution_notes", "")
    if not resolution or resolution.strip() == "":
        resolution = '<span style="color: #f59e0b;">⚠️ No resolution available — escalate to senior engineer</span>'
    
    return f"""
    <div class="result-card">
        <div class="card-header">
            <div>
                <strong style="font-size: 1.1rem; color: #e2e8f0;">#{index} — {result['application_name']}</strong>
                {env_badge}
            </div>
            <div style="text-align: right;">
                <div class="similarity-score">{similarity}%</div>
                <span class="{badge_class}">{confidence}</span>
            </div>
        </div>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 10px;">
            <div><span style="color: #94a3b8;">Failed Step:</span> <strong style="color: #e2e8f0;">{result['failed_step']}</strong></div>
            <div><span style="color: #94a3b8;">Environment:</span> <strong style="color: #e2e8f0;">{result.get('environment', 'N/A')}</strong></div>
        </div>
        <div style="margin-bottom: 8px;">
            <span style="color: #94a3b8;">Issue:</span>
            <div style="color: #cbd5e1; margin-top: 4px; padding: 8px; background: #0f172a; border-radius: 6px; font-size: 0.9rem;">{result['issue_description']}</div>
        </div>
        <div>
            <span style="color: #94a3b8;">Resolution:</span>
            <div style="color: #a7f3d0; margin-top: 4px; padding: 8px; background: #0f172a; border-radius: 6px; font-size: 0.9rem;">{resolution}</div>
        </div>
    </div>
    """


def format_ai_suggestion(suggestion: str) -> str:
    """Format the AI suggestion as a styled HTML box."""
    if not suggestion:
        return ""
    # Convert markdown bold **text** to <strong>text</strong>
    import re
    suggestion_html = suggestion.replace("\n", "<br>")
    suggestion_html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', suggestion_html)
    return f"""
    <div class="ai-suggestion-box">
        <h3>🤖 FixIT AI — Suggested Resolution</h3>
        <div style="color: #e2e8f0; line-height: 1.6;">{suggestion_html}</div>
    </div>
    """


def format_alerts(alerts: list, note: str = None) -> str:
    """Format alerts as HTML."""
    if not alerts and not note:
        return ""
    html = ""
    for alert in (alerts or []):
        html += f'<div class="alert-box">{alert}</div>'
    if note:
        html += f'<div class="alert-box" style="border-color: #3b82f6; background: #172554; color: #93c5fd;">{note}</div>'
    return html


# === Tab 1: Report Incident ===

def search_incidents(app_name, failed_step, description):
    """Handle the search form submission."""
    if not app_name or not failed_step or not description:
        return (
            '<div class="alert-box">Please fill in all fields before searching.</div>',
            "", "", "", "", "",
            gr.update(visible=False), gr.update(visible=False), gr.update(visible=False),
            "", "", "",
            gr.update(visible=False)
        )

    response = api_post("/search", {
        "application_name": app_name,
        "failed_step": failed_step,
        "description": description
    })

    if "error" in response:
        return (
            f'<div class="alert-box">{response["error"]}</div>',
            "", "", "", "", "",
            gr.update(visible=False), gr.update(visible=False), gr.update(visible=False),
            "", "", "",
            gr.update(visible=False)
        )

    results = response.get("similar_incidents", [])
    suggestion = response.get("ai_suggestion", "")
    alerts = response.get("alerts", [])
    note = response.get("note")

    # Build result cards HTML
    cards_html = format_alerts(alerts, note)
    for i, result in enumerate(results, 1):
        cards_html += format_result_card(result, i)

    if not results:
        cards_html += '<div class="alert-box" style="border-color: #3b82f6; background: #172554; color: #93c5fd;">No similar incidents found. Try a different description.</div>'

    suggestion_html = format_ai_suggestion(suggestion)

    # Prepare feedback data — store incident IDs for feedback buttons
    inc_ids = [r.get("incident_id", "") for r in results]
    environments = [r.get("environment", "prod") for r in results]
    fb_visible_1 = gr.update(visible=len(results) >= 1)
    fb_visible_2 = gr.update(visible=len(results) >= 2)
    fb_visible_3 = gr.update(visible=len(results) >= 3)

    return (
        cards_html, suggestion_html, description, app_name, failed_step, suggestion,
        fb_visible_1, fb_visible_2, fb_visible_3,
        inc_ids[0] if len(inc_ids) >= 1 else "",
        inc_ids[1] if len(inc_ids) >= 2 else "",
        inc_ids[2] if len(inc_ids) >= 3 else "",
        gr.update(visible=bool(suggestion)),
    )


def submit_ai_feedback(helpful, query, app_name, failed_step, suggestion):
    """Rate the AI suggested fix. If helpful, saves as new incident."""
    if not query or not app_name:
        return "No active search to rate."
    synthetic_id = f"AI-{hash(query + app_name) % 100000:05d}"
    response = api_post("/feedback", {
        "incident_id": synthetic_id,
        "query": query or "",
        "was_helpful": helpful,
        "application_name": app_name or "",
        "failed_step": failed_step or "",
        "description": query or "",
        "ai_suggestion": suggestion or "",
        "environment": "prod"
    })
    if "error" in response:
        return f"Error: {response['error']}"
    emoji = "👍" if helpful else "👎"
    return f"{emoji} {response.get('message', 'AI fix feedback recorded.')}"


def submit_feedback(incident_id, query, helpful, app_name="", failed_step="", suggestion=""):
    """Submit feedback. If helpful, auto-saves query as new incident in the database."""
    if not incident_id:
        return "No incident to rate."
    response = api_post("/feedback", {
        "incident_id": str(incident_id),
        "query": query or "",
        "was_helpful": helpful,
        "application_name": app_name or "",
        "failed_step": failed_step or "",
        "description": query or "",
        "ai_suggestion": suggestion or "",
        "environment": "prod"
    })
    if "error" in response:
        return f"Error: {response['error']}"
    emoji = "👍" if helpful else "👎"
    return f"{emoji} {response.get('message', 'Feedback recorded.')}"


# === Tab 2: Admin Panel ===

def load_all_incidents():
    """Load all incidents for admin view."""
    response = api_get("/incidents")
    if "error" in response:
        return pd.DataFrame(), f"Error: {response['error']}"
    incidents = response.get("incidents", [])
    if not incidents:
        return pd.DataFrame(), "No incidents in database."
    df = pd.DataFrame(incidents)
    display_cols = ["incident_id", "application_name", "failed_step", "environment",
                    "incident_date", "resolution_status", "issue_description", "resolution_notes"]
    available_cols = [c for c in display_cols if c in df.columns]
    return df[available_cols], f"Total: {len(incidents)} incidents"


def add_new_incident(inc_id, app_name, failed_step, description, environment, date, res_notes, res_status):
    """Add a new incident via the admin panel."""
    if not all([inc_id, app_name, failed_step, description, environment, date]):
        return "⚠️ Please fill in all required fields."
    
    response = api_post("/incidents", {
        "incident_id": inc_id,
        "application_name": app_name,
        "failed_step": failed_step,
        "issue_description": description,
        "environment": environment,
        "incident_date": date,
        "resolution_notes": res_notes or "",
        "resolution_status": res_status or "Unresolved"
    })
    if "error" in response:
        return f"❌ Error: {response['error']}"
    return f"✅ {response.get('message', 'Incident added successfully.')}"


def update_resolution_notes(inc_id, notes, status):
    """Update resolution for an existing incident."""
    if not inc_id or not notes:
        return "⚠️ Please provide incident ID and resolution notes."
    response = api_put(f"/incidents/{inc_id}/resolution", {
        "resolution_notes": notes,
        "resolution_status": status or "Resolved"
    })
    if "error" in response:
        return f"❌ Error: {response['error']}"
    return f"✅ {response.get('message', 'Resolution updated.')}"


def load_analytics():
    """Load and render analytics charts."""
    response = api_get("/analytics")
    if "error" in response:
        empty_fig = go.Figure()
        empty_fig.update_layout(template="plotly_dark", paper_bgcolor="#0f172a", plot_bgcolor="#0f172a")
        return empty_fig, empty_fig, empty_fig

    # Top 5 Apps — Bar Chart
    top_apps = response.get("top_apps", [])
    if top_apps:
        app_df = pd.DataFrame(top_apps)
        fig_apps = px.bar(
            app_df, x="application_name", y="count",
            title="Top 5 Applications by Incident Count",
            color="count", color_continuous_scale="blues",
            labels={"application_name": "Application", "count": "Incidents"}
        )
        fig_apps.update_layout(
            template="plotly_dark", paper_bgcolor="#0f172a", plot_bgcolor="#1e293b",
            font=dict(color="#e2e8f0"), title_font_size=16,
            showlegend=False, coloraxis_showscale=False
        )
    else:
        fig_apps = go.Figure()
        fig_apps.update_layout(template="plotly_dark", paper_bgcolor="#0f172a", title="No data")

    # Resolution Stats — Pie Chart
    res_stats = response.get("resolution_stats", [])
    if res_stats:
        res_df = pd.DataFrame(res_stats)
        fig_pie = px.pie(
            res_df, values="count", names="status",
            title="Resolved vs Unresolved",
            color="status",
            color_discrete_map={"Resolved": "#22c55e", "Unresolved": "#ef4444"}
        )
        fig_pie.update_layout(
            template="plotly_dark", paper_bgcolor="#0f172a",
            font=dict(color="#e2e8f0"), title_font_size=16
        )
        fig_pie.update_traces(textinfo="percent+label", textfont_size=13)
    else:
        fig_pie = go.Figure()
        fig_pie.update_layout(template="plotly_dark", paper_bgcolor="#0f172a", title="No data")

    # Top Failed Steps — Bar Chart
    top_steps = response.get("top_failed_steps", [])
    if top_steps:
        steps_df = pd.DataFrame(top_steps)
        fig_steps = px.bar(
            steps_df, x="failed_step", y="count",
            title="Top Failed Steps",
            color="count", color_continuous_scale="reds",
            labels={"failed_step": "Failed Step", "count": "Incidents"}
        )
        fig_steps.update_layout(
            template="plotly_dark", paper_bgcolor="#0f172a", plot_bgcolor="#1e293b",
            font=dict(color="#e2e8f0"), title_font_size=16,
            showlegend=False, coloraxis_showscale=False
        )
    else:
        fig_steps = go.Figure()
        fig_steps.update_layout(template="plotly_dark", paper_bgcolor="#0f172a", title="No data")

    return fig_apps, fig_pie, fig_steps


# === Tab 3: Incident History ===

def search_history(keyword, app_filter):
    """Search and filter incident history."""
    response = api_get("/incidents")
    if "error" in response:
        return pd.DataFrame(), f"Error: {response['error']}"
    
    incidents = response.get("incidents", [])
    if not incidents:
        return pd.DataFrame(), "No incidents found."
    
    df = pd.DataFrame(incidents)
    
    # Apply filters
    if app_filter and app_filter != "All":
        df = df[df["application_name"] == app_filter]
    
    if keyword and keyword.strip():
        keyword_lower = keyword.lower()
        mask = (
            df["issue_description"].str.lower().str.contains(keyword_lower, na=False) |
            df["resolution_notes"].str.lower().str.contains(keyword_lower, na=False) |
            df["incident_id"].str.lower().str.contains(keyword_lower, na=False)
        )
        df = df[mask]
    
    if df.empty:
        return pd.DataFrame(), "No matching incidents found."
    
    display_cols = ["incident_id", "application_name", "failed_step", "environment",
                    "incident_date", "resolution_status", "issue_description", "resolution_notes"]
    available_cols = [c for c in display_cols if c in df.columns]
    
    return df[available_cols], f"Found {len(df)} incident(s)"


def format_history_html(keyword, app_filter):
    """Search incidents and return styled HTML table with color-coded status."""
    response = api_get("/incidents")
    if "error" in response:
        return f'<div class="alert-box">{response["error"]}</div>'
    
    incidents = response.get("incidents", [])
    if not incidents:
        return '<div class="alert-box" style="border-color: #3b82f6; background: #172554; color: #93c5fd;">No incidents in database.</div>'
    
    df = pd.DataFrame(incidents)
    
    if app_filter and app_filter != "All":
        df = df[df["application_name"] == app_filter]
    if keyword and keyword.strip():
        keyword_lower = keyword.lower()
        mask = (
            df["issue_description"].str.lower().str.contains(keyword_lower, na=False) |
            df["resolution_notes"].str.lower().str.contains(keyword_lower, na=False) |
            df["incident_id"].str.lower().str.contains(keyword_lower, na=False)
        )
        df = df[mask]
    
    if df.empty:
        return '<div class="alert-box" style="border-color: #3b82f6; background: #172554; color: #93c5fd;">No matching incidents.</div>'
    
    rows_html = ""
    for _, row in df.iterrows():
        status = row.get("resolution_status", "Unknown")
        status_class = "status-resolved" if status == "Resolved" else "status-unresolved"
        env = row.get("environment", "")
        env_badge = ' <span class="badge-prod">🔴 PROD</span>' if str(env).lower() == "prod" else ""
        
        rows_html += f"""
        <tr style="border-bottom: 1px solid #334155;">
            <td style="padding: 10px; color: #93c5fd; font-weight: 600;">{row.get('incident_id', '')}</td>
            <td style="padding: 10px; color: #e2e8f0;">{row.get('application_name', '')}{env_badge}</td>
            <td style="padding: 10px; color: #e2e8f0;">{row.get('failed_step', '')}</td>
            <td style="padding: 10px; color: #cbd5e1; max-width: 300px; overflow: hidden; text-overflow: ellipsis;">{str(row.get('issue_description', ''))[:120]}...</td>
            <td style="padding: 10px;" class="{status_class}">{status}</td>
        </tr>
        """
    
    return f"""
    <div style="overflow-x: auto;">
        <table style="width: 100%; border-collapse: collapse; background: #0f172a; border-radius: 8px; overflow: hidden;">
            <thead>
                <tr style="background: #1e293b; border-bottom: 2px solid #3b82f6;">
                    <th style="padding: 12px; text-align: left; color: #94a3b8;">ID</th>
                    <th style="padding: 12px; text-align: left; color: #94a3b8;">Application</th>
                    <th style="padding: 12px; text-align: left; color: #94a3b8;">Failed Step</th>
                    <th style="padding: 12px; text-align: left; color: #94a3b8;">Issue Description</th>
                    <th style="padding: 12px; text-align: left; color: #94a3b8;">Status</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
    </div>
    <p style="color: #94a3b8; margin-top: 8px;">Showing {len(df)} incident(s)</p>
    """


# === Build Gradio App ===

def build_app():
    """Build and return the Gradio application."""
    with gr.Blocks(
        title="FixIT AI",
        css=CUSTOM_CSS,
        theme=gr.themes.Base(
            primary_hue="blue",
            secondary_hue="purple",
            neutral_hue="slate",
            font=gr.themes.GoogleFont("Inter")
        ).set(
            body_background_fill="#0f172a",
            body_background_fill_dark="#0f172a",
            block_background_fill="#1e293b",
            block_background_fill_dark="#1e293b",
            block_border_width="1px",
            block_border_color="#334155",
            block_border_color_dark="#334155",
            input_background_fill="#0f172a",
            input_background_fill_dark="#0f172a",
            button_primary_background_fill="*primary_500",
            button_primary_background_fill_hover="*primary_600",
        )
    ) as app:
        # Header
        gr.HTML("""
            <div class="app-header">
                <h1>🔧 FixIT AI</h1>
                <p>AI-Powered IT Incident Resolution Engine — Find fixes faster with intelligent similarity search</p>
            </div>
        """)

        with gr.Tabs():
            # ===== TAB 1: Report Incident =====
            with gr.Tab("🔍 Report Incident", id="report"):
                gr.Markdown("### Describe your incident to find similar past issues and get an AI-suggested fix")
                
                with gr.Row():
                    with gr.Column(scale=1):
                        app_name_input = gr.Dropdown(
                            choices=APP_NAMES, label="Application Name",
                            info="Select the affected application"
                        )
                    with gr.Column(scale=1):
                        failed_step_input = gr.Dropdown(
                            choices=FAILED_STEPS, label="Failed Step",
                            info="Select the step that failed"
                        )
                
                description_input = gr.Textbox(
                    label="Issue Description", lines=4,
                    placeholder="Describe the incident in detail. E.g.: Payment batch job failed at midnight, transactions not processing, DB timeout error...",
                    info="The more detail you provide, the better the results"
                )
                
                search_btn = gr.Button("🔍 Find Similar Incidents & Suggest Fix", variant="primary", size="lg")
                
                # Output sections
                results_html = gr.HTML(label="Similar Incidents")
                suggestion_html = gr.HTML(label="AI Suggestion")

                # AI Fix feedback row
                with gr.Row(visible=False) as ai_fb_row:
                    gr.Markdown("**Was the AI suggested fix helpful?**")
                    ai_fb_up = gr.Button("👍 Yes, it helped!", size="sm", scale=0, variant="primary")
                    ai_fb_down = gr.Button("👎 Not helpful", size="sm", scale=0)
                    ai_fb_msg = gr.Textbox(label="", interactive=False, show_label=False, scale=2)
                
                # Hidden state for feedback
                query_state = gr.State("")
                app_name_state = gr.State("")
                failed_step_state = gr.State("")
                suggestion_state = gr.State("")
                inc_id_1 = gr.State("")
                inc_id_2 = gr.State("")
                inc_id_3 = gr.State("")
                
                # Feedback section
                with gr.Row(visible=False) as fb_row_1:
                    gr.Markdown("**Rate Result #1:**")
                    fb_up_1 = gr.Button("👍 Helpful", size="sm", scale=0)
                    fb_down_1 = gr.Button("👎 Not Helpful", size="sm", scale=0)
                    fb_msg_1 = gr.Textbox(label="", interactive=False, show_label=False, scale=2)
                
                with gr.Row(visible=False) as fb_row_2:
                    gr.Markdown("**Rate Result #2:**")
                    fb_up_2 = gr.Button("👍 Helpful", size="sm", scale=0)
                    fb_down_2 = gr.Button("👎 Not Helpful", size="sm", scale=0)
                    fb_msg_2 = gr.Textbox(label="", interactive=False, show_label=False, scale=2)
                
                with gr.Row(visible=False) as fb_row_3:
                    gr.Markdown("**Rate Result #3:**")
                    fb_up_3 = gr.Button("👍 Helpful", size="sm", scale=0)
                    fb_down_3 = gr.Button("👎 Not Helpful", size="sm", scale=0)
                    fb_msg_3 = gr.Textbox(label="", interactive=False, show_label=False, scale=2)
                
                # Search click handler
                search_btn.click(
                    fn=search_incidents,
                    inputs=[app_name_input, failed_step_input, description_input],
                    outputs=[results_html, suggestion_html, query_state, app_name_state, failed_step_state, suggestion_state,
                             fb_row_1, fb_row_2, fb_row_3,
                             inc_id_1, inc_id_2, inc_id_3,
                             ai_fb_row]
                )

                # AI Fix feedback handlers
                ai_fb_up.click(
                    fn=lambda q, a, s, sg: submit_ai_feedback(True, q, a, s, sg),
                    inputs=[query_state, app_name_state, failed_step_state, suggestion_state],
                    outputs=[ai_fb_msg]
                )
                ai_fb_down.click(
                    fn=lambda q, a, s, sg: submit_ai_feedback(False, q, a, s, sg),
                    inputs=[query_state, app_name_state, failed_step_state, suggestion_state],
                    outputs=[ai_fb_msg]
                )

                # Per-result feedback handlers — pass app/step/suggestion so helpful clicks auto-save the incident
                fb_up_1.click(fn=lambda iid, q, a, s, sg: submit_feedback(iid, q, True, a, s, sg), inputs=[inc_id_1, query_state, app_name_state, failed_step_state, suggestion_state], outputs=[fb_msg_1])
                fb_down_1.click(fn=lambda iid, q, a, s, sg: submit_feedback(iid, q, False, a, s, sg), inputs=[inc_id_1, query_state, app_name_state, failed_step_state, suggestion_state], outputs=[fb_msg_1])
                fb_up_2.click(fn=lambda iid, q, a, s, sg: submit_feedback(iid, q, True, a, s, sg), inputs=[inc_id_2, query_state, app_name_state, failed_step_state, suggestion_state], outputs=[fb_msg_2])
                fb_down_2.click(fn=lambda iid, q, a, s, sg: submit_feedback(iid, q, False, a, s, sg), inputs=[inc_id_2, query_state, app_name_state, failed_step_state, suggestion_state], outputs=[fb_msg_2])
                fb_up_3.click(fn=lambda iid, q, a, s, sg: submit_feedback(iid, q, True, a, s, sg), inputs=[inc_id_3, query_state, app_name_state, failed_step_state, suggestion_state], outputs=[fb_msg_3])
                fb_down_3.click(fn=lambda iid, q, a, s, sg: submit_feedback(iid, q, False, a, s, sg), inputs=[inc_id_3, query_state, app_name_state, failed_step_state, suggestion_state], outputs=[fb_msg_3])

            # ===== TAB 2: Admin Panel =====
            with gr.Tab("⚙️ Admin Panel", id="admin"):
                gr.Markdown("### Manage incidents, add new entries, update resolutions, and view analytics")
                
                # View All Incidents
                with gr.Accordion("📋 View All Incidents", open=True):
                    refresh_btn = gr.Button("🔄 Refresh Incidents", size="sm")
                    incidents_count = gr.Textbox(label="Status", interactive=False)
                    incidents_table = gr.Dataframe(
                        label="All Incidents",
                        interactive=False,
                        wrap=True
                    )
                    refresh_btn.click(fn=load_all_incidents, outputs=[incidents_table, incidents_count])
                
                # Add New Incident
                with gr.Accordion("➕ Add New Incident", open=False):
                    with gr.Row():
                        new_inc_id = gr.Textbox(label="Incident ID", placeholder="INC-151")
                        new_app = gr.Dropdown(choices=APP_NAMES, label="Application")
                        new_step = gr.Dropdown(choices=FAILED_STEPS, label="Failed Step")
                    with gr.Row():
                        new_env = gr.Dropdown(choices=["prod", "staging", "dev"], label="Environment")
                        new_date = gr.Textbox(label="Incident Date", placeholder="2026-03-31")
                        new_status = gr.Dropdown(choices=["Resolved", "Unresolved"], label="Status", value="Unresolved")
                    new_desc = gr.Textbox(label="Issue Description", lines=3, placeholder="Describe the issue...")
                    new_res = gr.Textbox(label="Resolution Notes", lines=2, placeholder="How was it resolved? (optional)")
                    add_btn = gr.Button("➕ Add Incident", variant="primary")
                    add_result = gr.Textbox(label="Result", interactive=False)
                    add_btn.click(
                        fn=add_new_incident,
                        inputs=[new_inc_id, new_app, new_step, new_desc, new_env, new_date, new_res, new_status],
                        outputs=[add_result]
                    )
                
                # Update Resolution
                with gr.Accordion("✏️ Update Resolution", open=False):
                    with gr.Row():
                        upd_inc_id = gr.Textbox(label="Incident ID", placeholder="INC-001")
                        upd_status = gr.Dropdown(choices=["Resolved", "Unresolved"], label="Status", value="Resolved")
                    upd_notes = gr.Textbox(label="Resolution Notes", lines=3, placeholder="Enter the resolution details...")
                    upd_btn = gr.Button("✏️ Update Resolution", variant="primary")
                    upd_result = gr.Textbox(label="Result", interactive=False)
                    upd_btn.click(
                        fn=update_resolution_notes,
                        inputs=[upd_inc_id, upd_notes, upd_status],
                        outputs=[upd_result]
                    )
                
                # Analytics Dashboard
                with gr.Accordion("📊 Analytics Dashboard", open=False):
                    analytics_btn = gr.Button("📊 Load Analytics", size="sm")
                    with gr.Row():
                        chart_apps = gr.Plot(label="Top Applications")
                        chart_pie = gr.Plot(label="Resolution Status")
                    chart_steps = gr.Plot(label="Top Failed Steps")
                    analytics_btn.click(fn=load_analytics, outputs=[chart_apps, chart_pie, chart_steps])

            # ===== TAB 3: Incident History =====
            with gr.Tab("📜 Incident History", id="history"):
                gr.Markdown("### Browse and search through all incident records")
                
                with gr.Row():
                    history_keyword = gr.Textbox(
                        label="Search Keyword",
                        placeholder="Search by keyword in description, resolution, or ID...",
                        scale=2
                    )
                    history_app = gr.Dropdown(
                        choices=["All"] + APP_NAMES,
                        label="Filter by Application",
                        value="All",
                        scale=1
                    )
                    history_btn = gr.Button("🔍 Search", variant="primary", scale=0)
                
                history_output = gr.HTML(label="Results")
                
                history_btn.click(
                    fn=format_history_html,
                    inputs=[history_keyword, history_app],
                    outputs=[history_output]
                )
                
                # Also trigger on Enter key in keyword box
                history_keyword.submit(
                    fn=format_history_html,
                    inputs=[history_keyword, history_app],
                    outputs=[history_output]
                )

    return app


if __name__ == "__main__":
    app = build_app()
    app.launch(server_name="0.0.0.0", server_port=7860, share=False)
