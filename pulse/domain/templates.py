from typing import Any

from jinja2 import Environment, TemplateError, StrictUndefined, TemplateSyntaxError, meta

_JINJA = Environment(undefined=StrictUndefined, keep_trailing_newline=True)


def template_error(template: str | None) -> str | None:
    try:
        _JINJA.parse(template or "")
    except TemplateSyntaxError as error:
        return error.message
    return None


def template_fields(template: str | None) -> list[str]:
    try:
        parsed = _JINJA.parse(template or "")
    except TemplateSyntaxError:
        return []
    return sorted(meta.find_undeclared_variables(parsed))


def has_placeholder(template: str | None) -> bool:
    return bool(template_fields(template))


def fill_persona(template: str, row: dict[str, Any]) -> str:
    try:
        return _JINJA.from_string(template).render(**row)
    except TemplateError:
        return template
