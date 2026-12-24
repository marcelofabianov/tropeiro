"""Reads the models that the account offers in Codex."""

import json
from collections.abc import Callable

from tropeiro.domain.reasoning import CODEX_DEFAULT_EFFORTS, AccountModel
from tropeiro.infrastructure.process import run

_DEFAULT = AccountModel(id=None, name=None, efforts=(None, *CODEX_DEFAULT_EFFORTS))


def list_codex_models(on_models: Callable[[tuple[AccountModel, ...]], None]) -> None:
    run(["codex", "debug", "models"], lambda result: on_models(parse_catalog(result.output)))


def parse_catalog(output: str) -> tuple[AccountModel, ...]:
    try:
        listed = [item for item in json.loads(output)["models"] if item.get("visibility") == "list"]
        return (_DEFAULT, *(_parse_model(item) for item in listed))
    except (ValueError, KeyError, TypeError, AttributeError):
        return (_DEFAULT,)


def _parse_model(item: dict) -> AccountModel:
    levels = item.get("supported_reasoning_levels") or []
    return AccountModel(
        id=item["slug"],
        name=item.get("display_name") or item["slug"],
        efforts=(None, *(level["effort"] for level in levels)),
    )
