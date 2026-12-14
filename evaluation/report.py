"""LCEL report. Facts are computed in Python and reused as report inputs."""
import asyncio
import json

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel
from langsmith import tracing_context
from pydantic import BaseModel, Field

from agents.nvidia import ModelConfig, create_model
from evaluation.experiment import LIVE


class MissionReport(BaseModel):
    comparison: str = Field(description="Plain-English comparison of the two recorded runs", max_length=900)
    limitation: str = Field(description="A limitation of drawing conclusions from this experiment", max_length=300)
    next_trial: str = Field(description="One controlled experiment to try next", max_length=300)


def _outcomes(experiment):
    return [{k: row.get(k) for k in ("agent", "model", "profile", "outcome", "reason", "cores", "energy_remaining")}
            for row in experiment["agents"]]


def _efficiency(experiment):
    return [{k: row[k] for k in ("agent", "actions", "tool_calls", "invalid_actions", "model_calls", "execution_seconds")}
            for row in experiment["agents"]]


def report_chain(model):
    parser = PydanticOutputParser(pydantic_object=MissionReport)
    prepare = RunnableParallel(outcomes=RunnableLambda(_outcomes), efficiency=RunnableLambda(_efficiency))
    template = ChatPromptTemplate.from_messages([
        ("system", "Explain measured Agent Arena results in simple English. Ground statements only in the "
                   "provided metrics. Do not infer model reasoning or invent statistics. Mention that a single "
                   "pair cannot establish a general model or prompt advantage. Return one JSON object.\n{format}"),
        ("human", "Outcomes: {outcomes}\nEfficiency: {efficiency}"),
    ]).partial(format=parser.get_format_instructions())
    return (
        prepare
        | RunnableLambda(lambda data: {name: json.dumps(value) for name, value in data.items()})
        | template | model | parser
    )


def live_report(experiment: dict, config: ModelConfig, api_key: str) -> MissionReport:
    if experiment["mode"] != LIVE or any(
        row["outcome"] not in {"success", "game_failure", "limit"} for row in experiment["agents"]
    ):
        raise ValueError("A live report requires two completed live missions.")

    async def generate():
        with tracing_context(enabled=False):
            return await asyncio.wait_for(report_chain(create_model(config, api_key)).ainvoke(experiment),
                                          timeout=config.timeout + 2)

    return asyncio.run(generate())
