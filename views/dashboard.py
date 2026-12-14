"""Compare actual paired results and download the recorded evidence."""
import json

import plotly.express as px
import streamlit as st

from agents.nvidia import MODEL_NAMES, ModelConfig
from agents.quota import SharedLimitReached
from evaluation.experiment import DEMO, LIVE
from evaluation.metrics import as_csv, comparison_rows, success_summary
from evaluation.report import live_report
from views.art import COLORS
from views.state import SHARED_NOTICE, live_access

CHARTS = {
    "Energy remaining": "energy_remaining", "Energy used": "energy_used",
    "Cores collected": "cores", "Actions": "actions", "Invalid actions": "invalid_actions",
    "Tool calls": "tool_calls", "Model requests": "model_calls", "Execution time (s)": "execution_seconds",
    "Input tokens": "input_tokens", "Output tokens": "output_tokens",
}


def dashboard_page() -> None:
    st.title("Evaluation Dashboard")
    st.write("Compare the robots’ results across matches. See who reached the exit and how much energy they saved.")
    modes = (DEMO, LIVE)
    mode = st.radio("Result source", modes, index=modes.index(st.session_state.get("results_mode", DEMO)),
                    horizontal=True, key="evaluation_mode")
    history = [pair for pair in st.session_state.history if pair["mode"] == mode]
    if not history:
        st.info("Play a match in the Arena to see how far each robot got and how much energy it used.")
        return
    rows = comparison_rows(history, mode)
    summary = success_summary(rows)
    a, b, c, d = st.columns(4)
    a.metric("Matches", summary["pairs"])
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
        identity = {"Strategy": strategy}
        if mode == LIVE:
            identity.update({"Model": MODEL_NAMES.get(model, model), "Version": version})
        performance.append({
            **identity,
            "Successes": summary_group["successes"], "Missions": summary_group["completed_missions"],
            "Success rate": f"{group_rate:.0%}" if group_rate is not None else "—",
            "API failures": summary_group["api_failures"], "Interrupted": summary_group["interrupted"],
        })
    st.dataframe(performance, hide_index=True, width="stretch")

    chart = st.selectbox("Choose a metric", tuple(CHARTS), filter_mode=None)
    key = CHARTS[chart]
    chart_rows = [row for row in rows if row[key] is not None]
    if not chart_rows:
        st.info("This result set has no values for the selected metric.")
    else:
        trials = {item["id"]: f"Match {i}" for i, item in enumerate(reversed(history), 1)}
        figure = px.bar(
            [{**row, "match": trials[row["pair_id"]]} for row in chart_rows],
            x="match", y=key, color="agent", barmode="group",
            color_discrete_map=dict(zip(("Alpha", "Beta"), COLORS)),
            category_orders={"match": list(trials.values())},
            hover_data=["layout", "seed", "outcome", "model" if mode == LIVE else "policy", "pair_id"],
            labels={"match": "", "pair_id": "Match ID", key: chart, "agent": "Agent"},
        )
        figure.update_layout(
            paper_bgcolor="#171928", plot_bgcolor="#171928", font_color="#f5f5ff",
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
        selected = st.selectbox("Report trial", [item["id"] for item in eligible], filter_mode=None)
        st.caption("Generate one optional NVIDIA explanation of already calculated metrics. This is a separate request.")
        reports = st.session_state.setdefault("reports", {})
        if selected not in reports and st.button("Explain these results"):
            chosen = next(item for item in eligible if item["id"] == selected)
            try:
                model = ModelConfig(**chosen["model"])
                key_value, _ = live_access(model)
                if not key_value:
                    st.warning("Connect NVIDIA under Settings to generate a report.")
                    return
                with st.spinner("Generating and validating the report…"):
                    reports[selected] = live_report(chosen, model, key_value)
            except SharedLimitReached:
                st.warning(SHARED_NOTICE)
            except Exception:
                st.error("The report request failed or returned invalid structured output. Raw results are available above.")
        if selected in reports:
            report = reports[selected]
            st.text(report.comparison)
            st.text(f"Limitation · {report.limitation}")
            st.text(f"Next trial · {report.next_trial}")
