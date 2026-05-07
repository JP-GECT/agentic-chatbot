"""Agent responsible for extracting structured financial details as JSON."""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.schemas import FinancialDetails
from app.services.llm import get_chat_model
from app.services.pdf_loader import load_pdf_documents


class DetailsExtractionError(RuntimeError):
    """Raised when the model does not return valid structured details."""


DETAILS_SYSTEM_PROMPT = """You extract financial statement facts.
Return only valid JSON. Do not include markdown, comments, or explanation.
Return a JSON object matching this schema:
{
  "company_name": string or null,
  "fiscal_year": string or null,
  "net_sales": string or null,
  "net_income": string or null,
  "operating_income": string or null,
  "auditor": string or null,
  "source_pages": array of page numbers
}
Use only values explicitly present in the provided document text.
Extract only values found in the document.
If a value is missing or unclear, use null.
Include source page numbers where possible.
Do not guess or infer missing financial numbers."""

DETAILS_RETRY_SYSTEM_PROMPT = """Your previous response was not valid JSON.
Return JSON only, with no markdown and no surrounding text.
Use this exact object shape:
{
  "company_name": null,
  "fiscal_year": null,
  "net_sales": null,
  "net_income": null,
  "operating_income": null,
  "auditor": null,
  "source_pages": []
}
Replace null only with values explicitly found in the document.
Use null for every missing or uncertain field.
Use an empty array when source pages are unavailable."""


def _document_text(documents: list[Document], max_characters: int = 60000) -> str:
    """Format page text for the model while keeping the prompt bounded."""

    sections: list[str] = []
    remaining = max_characters
    for document in documents:
        content = document.page_content.strip()
        if not content:
            continue
        page = document.metadata.get("page")
        section = f"[Page {page}]\n{content}\n"
        if len(section) > remaining:
            sections.append(section[:remaining])
            break
        sections.append(section)
        remaining -= len(section)
        if remaining <= 0:
            break
    return "\n".join(sections)


def _message_content(response: Any) -> str:
    return str(getattr(response, "content", response)).strip()


def _parse_details_json(raw_content: str) -> FinancialDetails:
    cleaned = raw_content.strip()
    fenced_match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if fenced_match:
        cleaned = fenced_match.group(1).strip()

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        object_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not object_match:
            raise
        payload = json.loads(object_match.group(0))

    if not isinstance(payload, dict):
        raise ValueError("Details extraction response must be a JSON object.")
    if payload.get("source_pages") is None:
        payload["source_pages"] = []

    return FinancialDetails.model_validate(payload)


def _extract_with_prompt(
    model: Any,
    *,
    system_prompt: str,
    document_text: str,
    retry_reason: str | None = None,
) -> FinancialDetails:
    prompt_parts = []
    if retry_reason:
        prompt_parts.append(f"Validation error from previous response:\n{retry_reason}")
    prompt_parts.append(f"Document text:\n{document_text}")

    response = model.invoke(
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content="\n\n".join(prompt_parts)),
        ]
    )
    return _parse_details_json(_message_content(response))


def _save_details(details: FinancialDetails, settings: Settings) -> None:
    settings.details_json_path.parent.mkdir(parents=True, exist_ok=True)
    settings.details_json_path.write_text(
        details.model_dump_json(indent=2),
        encoding="utf-8",
    )


def run_details_extraction_agent(
    documents: list[Document] | None = None,
    settings: Settings | None = None,
    *,
    save: bool = True,
) -> FinancialDetails:
    """Extract important financial details and optionally persist them as JSON."""

    settings = settings or get_settings()
    documents = documents if documents is not None else load_pdf_documents(settings)
    text = _document_text(documents)
    if not text:
        raise ValueError("No extracted document text is available for details extraction.")

    model = get_chat_model(settings)
    first_error: Exception | None = None
    try:
        details = _extract_with_prompt(
            model,
            system_prompt=DETAILS_SYSTEM_PROMPT,
            document_text=text,
        )
    except (json.JSONDecodeError, ValueError, ValidationError) as exc:
        first_error = exc
        try:
            details = _extract_with_prompt(
                model,
                system_prompt=DETAILS_RETRY_SYSTEM_PROMPT,
                document_text=text,
                retry_reason=str(exc),
            )
        except (json.JSONDecodeError, ValueError, ValidationError) as retry_exc:
            raise DetailsExtractionError(
                "Details extraction failed because the model did not return valid "
                f"FinancialDetails JSON after one retry. First error: {first_error}. "
                f"Retry error: {retry_exc}"
            ) from retry_exc

    if save:
        _save_details(details, settings)

    return details
