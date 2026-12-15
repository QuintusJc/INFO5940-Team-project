"""Service container (U1-D13). Later units add their services as fields."""

from __future__ import annotations

from dataclasses import dataclass

from receiptchef.infra.llm_client import LLMClient


@dataclass(frozen=True)
class Services:
    llm_client: LLMClient
