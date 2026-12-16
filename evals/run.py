"""Compare the workflows on the same questions: uv run python -m evals.run

Results are saved as LangSmith experiments, which also record latency and token use.
"""

from langsmith import Client, evaluate

from app.adaptive_rag import choose_strategy
from app.agentic_rag import agentic_rag_graph, list_chunks
from app.citations import resolve_citations
from app.evaluated_rag import evaluate as judge_answer
from app.rag import NOT_COVERED, rag_graph

DATASET = "rag-blog-questions"

# (question, posts that should be cited, best strategy)
QUESTIONS: list[tuple[str, list[str], str]] = [
    ("¿Cómo configuro Apache Solr con DDEV?", ["configure-apache-solr-with-ddev"], "traditional"),
    ("¿Qué es el chunking y por qué importa en RAG?", ["chunking-for-rag"], "traditional"),
    ("¿Qué consejos da Eduardo para organizar el tiempo?", ["organizar-mi-tiempo"], "traditional"),
    ("What can Messi teach me about software development?", ["what-messi-can"], "traditional"),
    ("How do I set up WordPress with Docksal?", ["wordpress-locally"], "traditional"),
    ("¿Qué donó Eduardo a la UNTELS?", ["donacion-de-libros"], "traditional"),
    (
        "¿Cómo configuro PHPUnit en Drupal y cómo activo Xdebug en PhpStorm?",
        ["phpunit", "enable-xdebug"],
        "agentic",
    ),
    (
        "How do I expose localhost with Cloudflare and mock an API with Mocky?",
        ["exponer-localhost", "mocky"],
        "agentic",
    ),
    (
        "¿Dónde comió makis Eduardo y qué donó a la UNTELS?",
        ["delicious-makis", "donacion-de-libros"],
        "agentic",
    ),
    (
        "Compara los consejos de Eduardo para organizar el tiempo y para las entrevistas",
        ["organizar-mi-tiempo", "interview"],
        "agentic",
    ),
    ("¿Cuál es la capital de Australia?", [], "traditional"),
    ("What is the best recipe for ceviche?", [], "traditional"),
]


def traditional(inputs: dict) -> dict:
    state = rag_graph.invoke({"question": inputs["question"]})
    return describe(state["answer"], state["chunks"])


def agentic(inputs: dict) -> dict:
    state = agentic_rag_graph.invoke({"messages": [("human", inputs["question"])]})
    return describe(state["messages"][-1].text, list_chunks(state))


def router(inputs: dict) -> dict:
    return {"strategy": choose_strategy(inputs)["route"].strategy}


def describe(answer: str, chunks: list) -> dict:
    _, references = resolve_citations(answer, chunks)
    return {"answer": answer, "chunks": chunks, "cited": [post.url for post in references]}


def expected_posts_cited(outputs: dict, reference_outputs: dict) -> float:
    """Share of the expected posts that were cited. Off-topic questions must cite nothing."""
    expected, cited = reference_outputs["posts"], outputs["cited"]
    if not expected:
        return float(not cited)
    return sum(any(slug in url for url in cited) for slug in expected) / len(expected)


def faithful(inputs: dict, outputs: dict) -> bool:
    """Whether the judge finds the answer complete and supported by its sources."""
    if outputs["answer"] == NOT_COVERED:
        return True  # It makes no claims. expected_posts_cited catches a wrong refusal.
    verdict = judge_answer({**inputs, "answer": outputs["answer"], "chunks": outputs["chunks"]})
    return verdict["evaluation"].status == "approved"


def correct_strategy(outputs: dict, reference_outputs: dict) -> bool:
    return outputs["strategy"] == reference_outputs["strategy"]


def create_dataset(client: Client) -> None:
    if client.has_dataset(dataset_name=DATASET):
        return
    client.create_dataset(DATASET, description="Real questions about eduardotelaya.com posts")
    client.create_examples(
        dataset_name=DATASET,
        examples=[
            {"inputs": {"question": question}, "outputs": {"posts": posts, "strategy": strategy}}
            for question, posts, strategy in QUESTIONS
        ],
    )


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
