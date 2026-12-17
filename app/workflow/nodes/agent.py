"""The model decides whether to search again or answer."""

from typing import Literal

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, MessagesState

from app.prompts.agent import AGENT_PROMPT
from app.services.generation import NOT_COVERED
from app.services.llm import llm
from app.tools.search import search
from app.workflow.state import list_chunks

MAX_SEARCH_ROUNDS = 3

llm_with_tools = llm.bind_tools([search])


def agent(state: MessagesState) -> MessagesState:
    rounds = sum(
        isinstance(message, AIMessage) and bool(message.tool_calls) for message in state["messages"]
    )
    # After the last round the model no longer has tools, so it must answer.
    model = llm_with_tools if rounds < MAX_SEARCH_ROUNDS else llm
    response = model.invoke([SystemMessage(AGENT_PROMPT), *state["messages"]])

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
