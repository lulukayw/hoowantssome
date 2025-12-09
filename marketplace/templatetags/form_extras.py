# AI Use: Generated with ChatGPT on 12/4/2025
# Prompt: Generate a way for the toggles in our website to be able to change color once toggle is turned on 

from django import template
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter(name='add_class', is_safe=True)
def add_class(field, css):
    existing = field.field.widget.attrs.get("class", "")
    html = field.as_widget(attrs={"class": f"{existing} {css}".strip()})
    return mark_safe(html)
