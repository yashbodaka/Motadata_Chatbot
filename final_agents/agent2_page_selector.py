import os
from lxml import etree
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv

# --- Config ---
load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")

# --- LLM Setup ---
llm = ChatGroq(
    api_key=API_KEY,
    model="groq/compound",
    temperature=0
)


def parse_xml(path):
    """Parse XML file and return tree"""
    with open(path, "r", encoding="utf-8") as f:
        return etree.parse(f)


def build_section_hierarchy(xml_path):
    """Recursively build section hierarchy from XML"""
    tree = parse_xml(xml_path)
    root = tree.getroot()

    def recurse_section(elem):
        section_dict = {'sections': {}, 'pages': []}
        for page_elem in elem.findall('page'):
            page_name = page_elem.get('title') or page_elem.get('name')
            if page_name:
                section_dict['pages'].append(page_name)
        for child in elem.findall('section'):
            name = child.get('name')
            if name:
                section_dict['sections'][name] = recurse_section(child)
        return section_dict

    hierarchy = {'sections': {}, 'pages': []}
    for section in root.findall('section'):
        name = section.get('name')
        if name:
            hierarchy['sections'][name] = recurse_section(section)
    return hierarchy


def resolve_to_page(selected_name, section_hierarchy):
    """Auto-resolve selected name to actual page"""
    if selected_name in section_hierarchy.get('pages', []):
        return selected_name

    section = section_hierarchy.get('sections', {}).get(selected_name)
    if section:
        pages = section.get('pages', [])
        if pages:
            return pages[0]
        for subsection_name in section.get('sections', {}):
            page = resolve_to_page(subsection_name, section)
            if page:
                return page
    return None


def find_pages_with_metadata(section_name, xml_path):
    """Find pages inside section with header count & level"""
    xml_tree = parse_xml(xml_path)
    root = xml_tree.getroot()
    section_xpath = f".//section[@name='{section_name}']"
    section_nodes = root.xpath(section_xpath)

    if not section_nodes:
        print(f"⚠️ Section '{section_name}' not found in XML.")
        return []

    section_node = section_nodes[0]
    pages = []

    # ✅ FIRST: Get pages directly inside the section itself
    for page_elem in section_node.findall('page'):
        page_name = page_elem.get('title') or page_elem.get('name')
        page_level = int(section_node.get('level', '0'))
        headings_element = page_elem.find('headings')
        headers = [h.text for h in headings_element.findall('heading')] if headings_element is not None else []
        pages.append({
            'title': page_name,
            'level': page_level,
            'headers': headers
        })

    # ✅ SECOND: Get pages inside subsections
    for page_section in section_node.xpath(".//section"):
        page_name = page_section.get('name')
        page_level = page_section.get('level', '0')
        if not page_name or page_name == section_name:
            continue
        page_elements = page_section.findall('page')
        headers = []
        if page_elements:
            page_element = page_elements[0]
            headings_element = page_element.find('headings')
            if headings_element is not None:
                headers = [h.text for h in headings_element.findall('heading') if h.text]
        pages.append({
            'title': page_name,
            'level': int(page_level),
            'headers': headers
        })
    return pages


def choose_page(user_query, section_name, xml_path, keywords=None):
    """Agent 2: Choose the best page using page metadata and return sibling pages too"""
    # Debug info can be enabled via logging if needed
    # print(f"\n--- Agent 2: Page Selector ---")
    # print(f"Section: '{section_name}'")
    # if keywords:
    #     print(f"Keywords: {keywords}")

    pages = find_pages_with_metadata(section_name, xml_path)
    if not pages:
        # print(f"✅ No sub-pages found; using section as final page.")
        selected_page = section_name
    else:
        # print(f"📄 Found {len(pages)} pages in section '{section_name}'. Asking LLM to choose...")
        formatted_pages = []
        for page in pages:
            header_count = len(page['headers'])
            page_level = page['level']
            formatted_pages.append(
                f"{page['title']} (Level {page_level}, {header_count} headers)"
            )
        entries = "\n".join(formatted_pages)
        prompt = PromptTemplate(
            input_variables=["query", "section", "entries"],
            template="""User Query: {query}

You are analyzing pages inside the section "{section}" of our documentation.

Each page below includes:
- Page Title
- Depth Level (higher means more specific)
- Header Count (more headers usually means more detailed information)

**Pages:**
{entries}

**Your Task:**
- Select the single best page that answers the query.
- Prefer deeper-level pages and those with more headers for specific queries.
- Avoid shallow-level pages for specific or technical questions unless clearly appropriate.
- Only pick a generic page (like Level 1–2 with low headers) if the query clearly asks for general or introductory info.
- If no page seems like a perfect match, select the page that is the **closest** based on keywords, level, or header count. You must always select one page from the list.

**Critical Rule:**  
Your answer must be ONLY the page title, nothing else.

Now, provide the correct page title:"""
        )
        chain = prompt | llm
        agent2_out = chain.invoke({
            "query": user_query,
            "section": section_name,
            "entries": entries
        })
        selected_page = agent2_out.content.strip()
        # print(f"Agent 2 ➔ Selected Page: {selected_page}")

    # --- Section-to-page resolution ---
    section_hierarchy = build_section_hierarchy(xml_path)
    final_page = resolve_to_page(selected_page, section_hierarchy)

    # ✅ Fallback: Auto-select best available page
    if final_page is None:
        # print(f"⚠️ Selected page '{selected_page}' not found in XML. Falling back to closest page...")
        if pages:
            pages_sorted = sorted(
                pages, key=lambda p: (-p['level'], -len(p['headers']))
            )
            final_page = pages_sorted[0]['title']
            # print(f"✅ Fallback page selected: {final_page}")
        else:
            raise ValueError("❌ No pages available to fallback.")
    elif final_page != selected_page:
        pass
        # print(f"🔎 Resolved '{selected_page}' to actual page '{final_page}'")

    # ✅ Filter sibling pages: Select up to 3 most similar pages + selected page itself
    def similarity_score(page):
        level_diff = abs(page['level'] - next((p['level'] for p in pages if p['title'] == final_page), 0))
        header_diff = abs(len(page['headers']) - next((len(p['headers']) for p in pages if p['title'] == final_page), 0))
        return level_diff + header_diff

    sorted_siblings = sorted(
        [p for p in pages if p['title'] != final_page],
        key=similarity_score
    )

    # ✅ Pick top 3 most similar siblings (plus selected page itself)
    final_sibling_pages = [final_page] + [p['title'] for p in sorted_siblings[:3]]

    # print(f"👥 Sibling Pages Selected: {final_sibling_pages}")

    # ✅ Return BOTH selected page & sibling pages
    return {
        "selected_page": final_page,
        "sibling_pages": final_sibling_pages
    }

# ✅ Usage Example:
if __name__ == "__main__":
    section_name = input("Section name (from Agent 1): ")
    keywords = input("Extracted keywords (comma-separated from Agent 1): ").split(",")
    query = input("User query: ").strip()
    result = choose_page(query, section_name, keywords)
    print(f"\n📄 Selected Page for Agent 3: {result['selected_page']}")
    print(f"👥 Sibling Pages: {result['sibling_pages']}")
