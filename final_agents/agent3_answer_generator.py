import os
from lxml import etree

from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# --- Config ---
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")

# --- LLM Setup ---
llm = ChatGoogleGenerativeAI(
    api_key=API_KEY,
    model="gemini-2.5-flash",
    temperature=0
    # verbose=True  # disabled for production
)

MAX_SIBLING_PAGES = 3  # ✅ Change here to control how many sibling pages you load

def load_page_content(section_name, page_title, xml_path):
    """Load page content uniquely by section + page, extracting deeply nested <Content> tags."""
    try:
        tree = etree.parse(xml_path)
        root = tree.getroot()
        
        # Try to find the section using multiple search strategies
        sections = []
        
        # Strategy 1: Search by name attribute
        section_xpath = f".//section[@name='{section_name}']"
        sections = root.xpath(section_xpath)
        
        # Strategy 2: Search by title attribute if name search failed
        if not sections:
            section_xpath = f".//section[@title='{section_name}']"
            sections = root.xpath(section_xpath)
        
        # Strategy 3: Case-insensitive search if exact match failed
        if not sections:
            for section in root.xpath(".//section[@name] | .//section[@title]"):
                section_name_attr = section.get("name", "") or section.get("title", "")
                if section_name_attr.lower() == section_name.lower():
                    sections = [section]
                    break
        
        if not sections:
            # print(f"❌ Section '{section_name}' not found.")
            return None
        
        # Look for pages in all matching sections (there might be multiple)
        for section in sections:
            # Try exact title match first
            pages = section.xpath(f".//page[@title='{page_title}']")
            if not pages:
                # Try case-insensitive match
                for page in section.xpath(".//page[@title]"):
                    if page.get("title", "").lower() == page_title.lower():
                        pages = [page]
                        break
            
            if pages:
                page = pages[0]
                content_blocks = []
                
                # Extract all content elements (try both uppercase and lowercase)
                for content in page.xpath(".//Content | .//content"):
                    inner_text = ''.join(content.itertext()).strip()
                    if inner_text:
                        content_blocks.append(inner_text)
                
                if content_blocks:
                    word_count = sum(len(block.split()) for block in content_blocks)
                    # print(f"✅ Found page '{page_title}' under '{section_name}' with content.")
                    # print(f"📄 Loaded {word_count} words from page '{page_title}'.")
                    return "\n\n".join(content_blocks)
        
        # print(f"⚠️ No content found for page '{page_title}' under section '{section_name}'.")
        return None
    except Exception as e:
        print(f"❌ XML Parsing Error: {e}")
        return None

def generate_answer(section_name, selected_page, sibling_pages, user_query, xml_path):
    """Agent 3: Answer user query using multiple sibling pages' content."""
    # print(f"\n--- Agent 3: Answer Generator ---")
    
    # Determine the content XML path based on the sections XML path
    if "serviceops" in xml_path:
        content_xml_path = xml_path.replace("sections_hierarchy_with_headings.xml", "hierarchy_with_headers_filtered.xml")
    elif "aiops" in xml_path:
        # Handle the AIOps content file path
        content_xml_path = xml_path.replace("sections_hierarchy_with_headings.xml", "hierarchy_with_headers_filtered.xml")
    else:
        print(f"⚠️ Unknown domain in xml_path: {xml_path}")
        return "❌ Could not determine content file path."
    
    pages_to_load = [selected_page] + [p for p in sibling_pages if p != selected_page]
    pages_to_load = pages_to_load[:MAX_SIBLING_PAGES]  # Limit sibling pages
    
    all_contents = []
    for page in pages_to_load:
        content = load_page_content(section_name, page, content_xml_path)
        if content:
            # print(f"📄 Loaded {len(content.split())} words from page '{page}'.")
            all_contents.append(f"--- Page: {page} ---\n{content}")
        else:
            pass
            # print(f"⚠️ No content found for page '{page}'. Skipping.")

    if not all_contents:
        return "❌ No content could be loaded from any selected pages."

    combined_context = "\n\n".join(all_contents)
    
    # ✅ Add context length check to prevent timeouts
    context_words = len(combined_context.split())
    # print(f"📊 Total context length: {context_words} words")
    
    # ✅ Truncate if too long (Gemini has token limits)
    if context_words > 8000:  # Conservative limit
        # print(f"⚠️ Context too long ({context_words} words), truncating...")
        words = combined_context.split()
        combined_context = " ".join(words[:8000]) + "\n\n[Content truncated...]"

    prompt = PromptTemplate(
        input_variables=["query", "section_name", "context"],
        template="""
You are a ServiceOps documentation assistant.

Section: {section_name}
User Query: {query}

Documentation Content:
{context}

Instructions:
- Use only the provided content to answer.
- If the answer is in the content, explain it clearly.
- If the answer is incomplete or missing, say so honestly.
- Do NOT guess or make up information.

Answer:
""".strip()
    )

    # print("🤖 Calling LLM...")
    try:
        chain = prompt | llm
        result = chain.invoke({
            "query": user_query,
            "section_name": section_name,
            "context": combined_context
        })
        # print("✅ LLM response received")
        return result.content.strip()
    except Exception as e:
        print(f"❌ LLM Error: {str(e)}")
        return f"❌ Error generating answer: {str(e)}"

if __name__ == "__main__":
    section_name = input("Section Name: ")
    selected_page = input("Selected Page Title: ")
    sibling_pages = input("Sibling Pages (comma-separated): ").split(",")
    user_query = input("Your Query: ").strip()

    sibling_pages = [p.strip() for p in sibling_pages if p.strip()]
    answer = generate_answer(section_name, selected_page, sibling_pages, user_query)
    print(f"\n✅ Final Answer:\n{answer}")
