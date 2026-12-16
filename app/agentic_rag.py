"""Agentic RAG: the model decides what to search, and whether to search again.

START -> agent -> tools -> agent -> ... -> END
"""

from typing import Literal

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from app.citations import format_sources
from app.llm import llm
from app.rag import ANSWER_RULES, NOT_COVERED
from app.retrieval import SearchResult, search_blogs

MAX_SEARCH_ROUNDS = 3
CHUNKS_PER_SEARCH = 4

SYSTEM_PROMPT = f"""You are a search assistant for Eduardo Telaya's blog. You do not know what
the blog says, so you cannot answer until you have search results.

Step 1 - Search. Your first reply must only contain calls to the search tool:
- One topic: call search once.
- Several topics: call search once for each topic, with a short and specific query. For example,
  "How do I install Git and what is Docker?" needs two calls: "install Git" and "what is Docker".

Step 2 - Read the results. Search again only if something is still missing.

Step 3 - Answer, following these rules:
{ANSWER_RULES}"""


@tool(response_format="content_and_artifact")
def search(query: str) -> tuple[str, list[SearchResult]]:
    """Search Eduardo Telaya's blog posts. Use one short query about a single topic."""
    chunks = search_blogs(query, limit=CHUNKS_PER_SEARCH)
    # The model reads the text. The artifact keeps the original chunks for the references.
    return format_sources(chunks) or "No results.", chunks


llm_with_tools = llm.bind_tools([search])


def list_searches(state: MessagesState) -> list[str]:
    return [
        call["args"].get("query", "")
        for message in state["messages"]
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]


def list_chunks(state: MessagesState) -> list[SearchResult]:
    return [
        chunk
        for message in state["messages"]
        if isinstance(message, ToolMessage)
        for chunk in message.artifact or []
    ]


def agent(state: MessagesState) -> MessagesState:
    rounds = sum(
        isinstance(message, AIMessage) and bool(message.tool_calls)
        for message in state["messages"]
    )
    # After the last round the model no longer has tools, so it must answer.
    model = llm_with_tools if rounds < MAX_SEARCH_ROUNDS else llm
    response = model.invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])

    if response.tool_calls or list_chunks(state):
        return {"messages": [response]}

    # Without sources, the answer would come from the model's memory. If the model skipped
    # its first search, search for the question itself. Otherwise, nothing was found.
    if rounds == 0:
        question = state["messages"][-1].text
        first_search = {"name": "search", "args": {"query": question}, "id": "first-search"}
        return {"messages": [AIMessage("", tool_calls=[first_search])]}
    return {"messages": [AIMessage(NOT_COVERED)]}


def route_after_agent(state: MessagesState) -> Literal["tools", "__end__"]:
    return "tools" if state["messages"][-1].tool_calls else END


builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode([search]))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route_after_agent)
builder.add_edge("tools", "agent")
agentic_rag_graph = builder.compile(name="agentic-rag")
