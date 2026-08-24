"""Diagnóstico de oportunidade via Claude Agent SDK."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, query
from pydantic import ValidationError

from src.modelos import Diagnostico, Lead

logger = logging.getLogger(__name__)

MODEL = "claude-haiku-4-5-20251001"
_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "diagnostico.md"
_PROMPT_SISTEMA: str | None = None


def _carregar_prompt() -> str:
    global _PROMPT_SISTEMA
    if _PROMPT_SISTEMA is None:
        _PROMPT_SISTEMA = _PROMPT_PATH.read_text(encoding="utf-8")
    return _PROMPT_SISTEMA


def _tirar_fences(texto: str) -> str:
    """Remove ```json ... ``` se presente; deixa o JSON cru."""
    texto = texto.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", texto, re.DOTALL)
    if m:
        return m.group(1).strip()
    return texto


async def diagnosticar(lead: Lead) -> Diagnostico | None:
    """Chama Claude para gerar o diagnóstico. None em caso de falha."""
    prompt_sistema = _carregar_prompt()

    payload = {
        "nome": lead.nome,
        "categoria_normalizada": lead.categoria,
        "rating": lead.rating,
        "total_reviews": lead.total_reviews,
        "website": lead.website or None,
        "status_site": lead.status_site,
        "endereco": lead.endereco,
    }
    user_prompt = (
        "Lead a diagnosticar:\n```json\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n```\nRetorne APENAS o JSON."
    )

    options = ClaudeAgentOptions(
        model=MODEL,
        system_prompt=prompt_sistema,
        allowed_tools=[],
    )

    resposta = ""
    async for msg in query(prompt=user_prompt, options=options):
        if hasattr(msg, "content"):
            for bloco in msg.content:
                if hasattr(bloco, "text"):
                    resposta += bloco.text

    raw = _tirar_fences(resposta)
    if not raw:
        logger.warning("Resposta vazia do Claude para lead=%s", lead.nome)
        return None

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.warning(
            "JSON inválido do Claude para lead=%s: %s | resposta=%r",
            lead.nome,
            exc,
            raw[:200],
        )
        return None

    try:
        return Diagnostico(**data)
    except ValidationError as exc:
        logger.warning(
            "Schema inválido do Claude para lead=%s: %s",
            lead.nome,
            exc,
        )
        return None
