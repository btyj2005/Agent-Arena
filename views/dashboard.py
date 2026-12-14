"""Compare actual paired results and download the recorded evidence."""
import json

import plotly.express as px
import streamlit as st

from agents.nvidia import ModelConfig
from evaluation.experiment import DEMO, LIVE
from evaluation.metrics import as_csv, comparison_rows, success_summary
from evaluation.report import live_report
from views.render import COLORS
from views.state import api_key

CHARTS = {
    "Energy remaining": "energy_remaining", "Energy used": "energy_used",
    "Cores collected": "cores", "Actions": "actions", "Invalid actions": "invalid_actions",
    "Tool calls": "tool_calls", "Model requests": "model_calls", "Execution time (s)": "execution_seconds",
    "Input tokens": "input_tokens", "Output tokens": "output_tokens",
}


def dashboard_page() -> None:
    st.title("Evaluation Dashboard")
    st.write("Compare measured mission outcomes, inspect paired trials and export the evidence.")
    mode = st.radio("Result source", (DEMO, LIVE), horizontal=True, key="evaluation_mode")
    history = [pair for pair in st.session_state.history if pair["mode"] == mode]
    if not history:
        st.info("No results here yet. Finish or stop a paired experiment in Agent Arena to populate this dashboard.")
        return
    rows = comparison_rows(history, mode)
    summary = success_summary(rows)
    a, b, c, d = st.columns(4)
    a.metric("Paired trials", summary["pairs"])
    rate = summary["success_rate"]
    b.metric("Success rate", f"{rate:.0%}" if rate is not None else "—")
    c.metric("API failures", summary["api_failures"])
    d.metric("Interrupted", summary["interrupted"])
    st.caption(f"Success rate uses {summary['completed_missions']} completed missions. Run limits count as "
               "unsuccessful outcomes. API failures and interruptions are excluded. Missing provider usage is blank.")

    buckets = {}
    for row in rows:
        group = (row["policy"] or row["profile"], row["prompt_version"], row["model"])
        buckets.setdefault(group, []).append(row)
    performance = []
    for (strategy, version, model), group in buckets.items():
        summary_group = success_summary(group)
        group_rate = summary_group["success_rate"]
        performance.append({
            "Strategy": strategy, "Version": version, "Model": model,
            "Successes": summary_group["successes"], "Missions": summary_group["completed_missions"],
            "Success rate": f"{group_rate:.0%}" if group_rate is not None else "—",
            "API failures": summary_group["api_failures"], "Interrupted": summary_group["interrupted"],
        })
    st.dataframe(performance, hide_index=True, width="stretch")

    chart = st.selectbox("Choose a metric", tuple(CHARTS))
    key = CHARTS[chart]
    chart_rows = [row for row in rows if row[key] is not None]
    if not chart_rows:
        st.info("This result set has no values for the selected metric.")
    else:
        figure = px.bar(
            chart_rows, x="pair_id", y=key, color="agent", barmode="group",
            color_discrete_map=dict(zip(("Alpha", "Beta"), COLORS)),
            hover_data=["layout", "seed", "outcome"],
            labels={"pair_id": "Paired trial", key: chart, "agent": "Agent"},
        )
        figure.update_layout(
            paper_bgcolor="#111e2a", plot_bgcolor="#111e2a", font_color="#e0ecf6",
            margin=dict(l=12, r=12, t=18, b=18), height=310, legend_title_text="",
        )
        st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})

    st.subheader("Experiment history")
    st.dataframe(rows, hide_index=True, width="stretch")
    left, right = st.columns(2)
    left.download_button("Download CSV", as_csv(rows), f"agent-arena-{mode.split()[0].lower()}.csv",
                         "text/csv", on_click="ignore")
    right.download_button("Download JSON with tool traces", json.dumps(history, indent=2),
                          "agent-arena-traces.json", "application/json", on_click="ignore")

    eligible = [item for item in history if all(row["outcome"] in {"success", "game_failure", "limit"}
                                                for row in item["agents"])]
    if mode == LIVE and eligible:
        st.subheader("LCEL mission report")
        selected = st.selectbox("Report trial", [item["id"] for item in eligible])
        st.caption("Generate one optional NVIDIA explanation of already calculated metrics. This is a separate request.")
        reports = st.session_state.setdefault("reports", {})
        if selected not in reports and st.button("Explain these results"):
            key_value = api_key()
            if not key_value:
                st.warning("Add your NVIDIA API key in the sidebar first.")
                return
            chosen = next(item for item in eligible if item["id"] == selected)
            try:
                with st.spinner("Generating and validating the report…"):
                    reports[selected] = live_report(chosen, ModelConfig(**chosen["model"]), key_value)
            except Exception:
                st.error("The report request failed or returned invalid structured output. Raw results are available above.")
        if selected in reports:
            report = reports[selected]
            st.text(report.comparison)
            st.text(f"Limitation · {report.limitation}")
            st.text(f"Next trial · {report.next_trial}")
