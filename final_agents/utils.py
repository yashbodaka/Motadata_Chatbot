import markdown
import bleach
import os
import re
import xml.etree.ElementTree as ET

def render_markdown_to_html(markdown_text):
    """Convert Markdown to safe, syntax-highlighted HTML."""
    
    # --- PRE-PROCESSING FIXES FOR BROKEN LLM MARKDOWN ---

    # 1. Fix broken bold usage like "Type* *" -> "**Type**"
    markdown_text = re.sub(r'(\w+)\*\s+\*', r'**\1**', markdown_text)

    # 2. Handle lines starting with "*Text:" (Convert to H3 Heading "### Text")
    # This matches "*Type:" or "* Parameters:" -> "### Type"
    # We remove the colon for a cleaner heading look, or keep it if preferred. 
    # Let's keep the colon but make it a header.
    markdown_text = re.sub(r'(?m)^\s*\*\s*([^*]+?):', r'### \1', markdown_text)

    # 3. Fix missing space in list items (e.g., *Item -> * Item)
    # Exclude cases where * is followed by space or another * (bold/italic)
    markdown_text = re.sub(r'(?m)^(\s*)\*(?![ \t*])', r'\1* ', markdown_text)

    # 4. Fix inline stray stars like "Go to *Menu" -> "Go to **Menu**"
    # Matches a star preceded by space, followed by text, NOT followed by another star.
    markdown_text = re.sub(r'(?<=\s)\*([a-zA-Z0-9_]+)(?![a-zA-Z0-9_*])', r'**\1**', markdown_text)

    # 5. Ensure bullet points start on new lines
    # This replaces " * " with "\n* " to catch squashed lists
    markdown_text = markdown_text.replace('* ', '\n* ')

    # Convert Markdown to HTML with code highlighting
    html = markdown.markdown(
        markdown_text,
        extensions=[
            "markdown.extensions.fenced_code",
            "markdown.extensions.codehilite",  # syntax highlighting
            "markdown.extensions.tables"
        ]
    )

    # Clean HTML using bleach
    # Add lists and other common markdown tags explicitly to be safe
    extra_tags = [
        "p", "pre", "code", "span", "div",
        "h1", "h2", "h3", "h4", "h5", "h6",
        "table", "thead", "tbody", "tr", "th", "td",
        "ul", "ol", "li", "blockquote", "hr", "br",
        "strong", "em", "b", "i", "u", "s", "del", "a", "img"
    ]
    
    cleaned_html = bleach.clean(
        html,
        tags=list(set(list(bleach.sanitizer.ALLOWED_TAGS) + extra_tags)),
        attributes={
            "*": ["class", "style", "id"],
            "a": ["href", "title", "target"],
            "img": ["src", "alt", "title", "width", "height"]
        },
        strip=True
    )

    return cleaned_html

def load_sections_map(source_root):
    """
    Walk aiops/ and serviceops/ under source_root and return
    a dict mapping each <section name> → its XML file path.
    """
    sections_map = {}
    for domain in ("aiops", "serviceops"):
        xml_path = os.path.join(source_root, domain, "sections_hierarchy_with_headings.xml")
        if not os.path.exists(xml_path):
            continue
        tree = ET.parse(xml_path)
        def recurse(sec):
            name = sec.get("name")
            if name:
                sections_map[name] = xml_path
            for child in sec.findall("section"):
                recurse(child)
        recurse(tree.getroot())
    return sections_map
