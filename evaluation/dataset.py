"""Real questions about the blog, with the posts that answer them."""

from langsmith import Client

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
