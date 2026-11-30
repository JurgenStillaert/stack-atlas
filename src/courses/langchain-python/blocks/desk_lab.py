"""Small, inspectable runtime fixtures used in the foundations and retrieval labs."""

import re

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class RequestTape(BaseChatModel):
    """Request one named tool per scripted step, then read its actual last result."""

    steps: list[dict]

    @property
    def _llm_type(self):
        return "desk-request-tape"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        results = [message for message in messages if isinstance(message, ToolMessage)]
        index = len(results)
        if index < len(self.steps):
            step = self.steps[index]
            reply = AIMessage(content="", tool_calls=[{
                "id": f"job-{index + 1}", "name": step["name"], "args": step["args"],
            }])
        else:
            reply = AIMessage(content=results[-1].content if results else "No lookup requested.")
        return ChatResult(generations=[ChatGeneration(message=reply)])


class WordAxes(Embeddings):
    """Each vocabulary word is one coordinate, measured by whole-word frequency."""

    def __init__(self, vocabulary):
        self.vocabulary = [word.casefold() for word in vocabulary]

    def embed_query(self, text):
        words = re.findall(r"\w+", text.casefold())
        return [float(words.count(term)) for term in self.vocabulary]

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]
