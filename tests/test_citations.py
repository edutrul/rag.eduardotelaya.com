from app.services.citations import list_posts, resolve_citations
from app.services.retrieval import SearchResult


def chunk(id_: int, url: str) -> SearchResult:
    return SearchResult(id=id_, title=f"Post {url}", url=url, section="", content="")


CHUNKS = [chunk(10, "/a"), chunk(11, "/a"), chunk(20, "/b")]


def test_chunk_ids_become_post_numbers_in_order_of_use():
    answer, references = resolve_citations("Uno [20]. Dos [10]. Tres [11].", CHUNKS)
    assert answer == "Uno [1]. Dos [2]. Tres [2]."
    assert [(r.number, r.url) for r in references] == [(1, "/b"), (2, "/a")]


def test_grouped_citations_are_split_and_deduplicated():
    answer, _ = resolve_citations("Todo [10, 11, 20].", CHUNKS)
    assert answer == "Todo [1][2]."


def test_other_numbers_in_brackets_are_left_alone():
    answer, references = resolve_citations("Usa items[0].", CHUNKS)
    assert answer == "Usa items[0]."
    assert references == []


def test_posts_are_listed_once():
    assert [(post.number, post.url) for post in list_posts(CHUNKS)] == [(1, "/a"), (2, "/b")]
