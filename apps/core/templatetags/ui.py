"""Small drawing helpers: icons and the block glyph used in the infographics. No images, no fonts, no network."""
from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

ICONS = {
    "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
    "users": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M16 5a3.2 3.2 0 010 6"/><path d="M18 14.5c1.8.8 3 2.7 3 5.5"/>',
    "sliders": '<path d="M4 6h8M18 6h2M4 12h2M12 12h8M4 18h10M20 18h0"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
    "plug": '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 01-12 0z"/><path d="M12 17v4"/>',
    "journal": '<path d="M6 3h12v18H6z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    "box": '<path d="M3 8l9-5 9 5v8l-9 5-9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/>',
    "store": '<path d="M4 9l1.5-5h13L20 9v11H4z"/><path d="M4 9c0 1.7 1.8 3 4 3s4-1.3 4-3c0 1.7 1.8 3 4 3s4-1.3 4-3"/><path d="M10 20v-5h4v5"/>',
    "cog": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9L7 7M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    "truck": '<path d="M2 6h11v10H2zM13 10h5l3 3v3h-8"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    "steering": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="M12 14v7M10 12H3.5M14 12h6.5"/>',
    "tag": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8 8 0 019.5 4 8 8 0 1020 14.5z"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "logout": '<path d="M9 4H5v16h4M16 8l4 4-4 4M20 12H9"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "back": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "edit": '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
    "check": '<path d="M5 12l5 5 9-10"/>',
    "alert": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    "cart": '<path d="M3 4h2.5l2 11h10.5l2-8H6.5"/><circle cx="9" cy="19.5" r="1.5"/><circle cx="17" cy="19.5" r="1.5"/>',
    "chart": '<path d="M4 20V4M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    "wallet": '<path d="M4 7h14a2 2 0 012 2v10H6a2 2 0 01-2-2z"/><path d="M4 7V6a2 2 0 012-2h11"/><circle cx="16" cy="13.5" r="1.2"/>',
    "download": '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "pause": '<circle cx="12" cy="12" r="9"/><path d="M10 9v6M14 9v6"/>',
    "stack": '<path d="M4 20h16M6 20v-9h5v9M13 20V5h5v15"/>',
    "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
}


@register.simple_tag
def icon(name):
    return mark_safe(f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>')


@register.simple_tag
def block_glyph(size, kind, label=""):
    """Top view of a sandcrete block. Width follows the size in inches; hollow blocks show their two voids.
    The shape (not colour) tells hollow from solid."""
    w = {4: 56, 5: 70, 6: 84}.get(size, 70)
    h, pad = 38, 2
    holes = ""
    if kind == "hollow":
        hw = (w - 24) / 2
        holes = "".join(
            f'<rect class="hole" x="{x:.1f}" y="9" width="{hw:.1f}" height="20" rx="3"/>'
            for x in (8, 8 + hw + 8)
        )
    return format_html(
        '<svg class="blk {}" viewBox="0 0 {} {}" width="{}" height="{}" role="img" aria-label="{}">'
        '<rect class="shape" x="{}" y="{}" width="{}" height="{}" rx="5"/>{}</svg>',
        kind, w + 2 * pad, h + 2 * pad, w + 2 * pad, h + 2 * pad, label or f'{kind} {size} inch block',
        pad, pad, w, h, mark_safe(holes),
    )


@register.simple_tag
def logo():
    return mark_safe(
        '<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="9" width="36" height="22" rx="5" fill="#f5b800"/>'
        '<rect x="8" y="14" width="10" height="12" rx="2.5" fill="#1b1500"/><rect x="22" y="14" width="10" height="12" rx="2.5" fill="#1b1500"/></svg>'
    )
