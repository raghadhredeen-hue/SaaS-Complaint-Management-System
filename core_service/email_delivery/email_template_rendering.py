"""`EmailTemplateRendering`: renders an email body with Jinja2; every email extends `base_email_layout.html`.

Templates are looked up in each context's `email_templates` folder, then in
this folder (the shared layout). Autoescaping is on, so tenant and customer
text cannot inject HTML.
"""

from collections.abc import Sequence
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

SHARED_EMAIL_TEMPLATES_DIRECTORY = Path(__file__).parent / "email_templates"


class EmailTemplateRendering:
    def __init__(self, context_template_directories: Sequence[Path]) -> None:
        self._environment = Environment(
            loader=FileSystemLoader([*context_template_directories, SHARED_EMAIL_TEMPLATES_DIRECTORY]),
            autoescape=select_autoescape(["html"]),
            undefined=StrictUndefined,
        )

    def render_email(self, template_name: str, **variables: object) -> str:
        return self._environment.get_template(template_name).render(**variables)
