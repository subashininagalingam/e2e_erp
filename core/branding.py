"""The 'Errors2Experts' wordmark is always shown in the logo colours: Errors = red, 2 = amber, Experts = green."""
from django.utils.html import escape
from django.utils.safestring import mark_safe

NAME = "Errors2Experts"
WEBSITE_URL = "https://www.errors2experts.com/"
RED, AMBER, GREEN = "#D02828", "#F0C030", "#289830"
WORDMARK_HTML = (f'<span style="color:{RED}">Errors</span><span style="color:{AMBER}">2</span><span style="color:{GREEN}">Experts</span>')
WORDMARK_RL = f'<font color="{RED}">Errors</font><font color="{AMBER}">2</font><font color="{GREEN}">Experts</font>'


def brand_html(text):
    """Escape text for HTML and colour every 'Errors2Experts' in it."""
    return mark_safe(escape(text or "").replace(NAME, WORDMARK_HTML))  # noqa: S308 - text escaped first


def brand_rl(text):
    """Same for reportlab Paragraph markup."""
    return escape(text or "").replace(NAME, WORDMARK_RL)