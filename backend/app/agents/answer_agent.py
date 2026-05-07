"""Agent responsible for producing grounded answers from retrieved chunks."""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Settings
from app.schemas import ChatResponse, SourceChunk
from app.services.llm import get_chat_model


ANSWER_SYSTEM_PROMPT = """You answer questions using only the retrieved context.
Do not use outside knowledge.
Do not invent financial figures, facts, or citations.
If the answer is not in the context, say:
"I could not find that information in the financial statement."
Keep the answer concise.
Include source page numbers from the retrieved context when they are available."""


def _format_context(chunks: list[SourceChunk]) -> str:
    sections: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        page = chunk.page if chunk.page is not None else "unknown"
        source = chunk.source or "unknown"
        sections.append(
            f"[Chunk {index} | page {page} | source {source}]\n{chunk.content}"
        )
    return "\n\n".join(sections)


def _message_content(response: Any) -> str:
    return str(getattr(response, "content", response)).strip()


def run_answer_agent(
    question: str,
    chunks: list[SourceChunk],
    settings: Settings | None = None,
) -> ChatResponse:
    """Answer a question from retrieved chunks and return the cited sources."""

    if not question.strip():
        raise ValueError("Question must not be empty.")

    if not chunks:
        return ChatResponse(
            answer="I could not find that information in the financial statement.",
            sources=[],
        )

    model = get_chat_model(settings)
    response = model.invoke(
        [
            SystemMessage(content=ANSWER_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Question:\n{question.strip()}\n\n"
                    f"Retrieved context:\n{_format_context(chunks)}\n\n"
                    "Answer using only the retrieved context. Cite page numbers for "
                    "each financial figure or factual claim when the page is known."
                )
            ),
        ]
    )

    return ChatResponse(
        answer=_message_content(response),
        sources=chunks,
    )
