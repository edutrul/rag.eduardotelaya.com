"""Compare the workflows on the same questions: uv run python -m evaluation

Results are saved as LangSmith experiments, which also record latency and token use.
"""

from langsmith import Client, evaluate

from app.services.citations import resolve_citations
from app.services.router import pick_strategy
from app.workflow.graphs.agentic import agentic_rag_graph
from app.workflow.graphs.traditional import rag_graph
from app.workflow.state import list_chunks
from evaluation.dataset import DATASET, create_dataset
from evaluation.evaluators import correct_strategy, expected_posts_cited, faithful


def traditional(inputs: dict) -> dict:
    state = rag_graph.invoke({"question": inputs["question"]})
    return describe(state["answer"], state["chunks"])


def agentic(inputs: dict) -> dict:
    state = agentic_rag_graph.invoke({"messages": [("human", inputs["question"])]})
    return describe(state["messages"][-1].text, list_chunks(state))


def router(inputs: dict) -> dict:
    return {"strategy": pick_strategy(inputs["question"]).strategy}


def describe(answer: str, chunks: list) -> dict:
    _, references = resolve_citations(answer, chunks)
    return {"answer": answer, "chunks": chunks, "cited": [post.url for post in references]}


def main() -> None:
    client = Client()
    create_dataset(client)
    experiments = [
        (traditional, [expected_posts_cited, faithful]),
        (agentic, [expected_posts_cited, faithful]),
        (router, [correct_strategy]),
    ]
    for target, evaluators in experiments:
        results = evaluate(
            target,
            data=DATASET,
            evaluators=evaluators,
            experiment_prefix=target.__name__,
            max_concurrency=1,  # One local model: parallel runs would distort the latency.
            client=client,
        )
        print_summary(target.__name__, list(results))


def print_summary(name: str, rows: list[dict]) -> None:
    print(f"\n{name}")
    scores: dict[str, list[float]] = {}
    for row in rows:
        run = row["run"]
        seconds = (run.end_time - run.start_time).total_seconds()
        scores.setdefault("seconds", []).append(seconds)
        line = []
        for result in row["evaluation_results"]["results"]:
            scores.setdefault(result.key, []).append(float(result.score or 0))
            line.append(f"{result.key}={float(result.score or 0):.2f}")
        question = row["example"].inputs["question"]
        print(f"  {seconds:5.1f}s  {'  '.join(line)}  {question}")
    for key, values in scores.items():
        print(f"  average {key}: {sum(values) / len(values):.2f}")


if __name__ == "__main__":
    main()
