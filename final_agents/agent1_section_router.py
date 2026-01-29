import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
from utils import load_sections_map

# --- Config ---
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")
SOURCE_ROOT = r"D:\internship\MotadataChatbot\final_source"
SECTIONS_MAP = load_sections_map(SOURCE_ROOT)
SECTION_NAMES = sorted(SECTIONS_MAP.keys())

# --- LLM Setup ---
llm = ChatGoogleGenerativeAI(
    api_key=API_KEY,
    model="gemini-2.5-flash",
    temperature=0  # More factual, less creative
)


def choose_section(user_query):
    """Agent 1: Choose the best documentation section & extract keywords."""
    section_names = SECTION_NAMES
    if not section_names:
        print("❌ No sections found in XML.")
        return None

    sections_list = "\n".join(f"- {name}" for name in section_names)

    prompt = PromptTemplate(
        input_variables=["query", "sections"],
        template="""
You are a documentation assistant. Your tasks:
1. Analyze the user's query carefully.
2. Select the most relevant section from the provided list.
3. Extract 2–3 important keywords from the query.

VERY IMPORTANT:
- Only return valid JSON, nothing else.
- DO NOT explain or describe anything else.
- Your reply must ONLY contain the valid JSON object as described.
- Do NOT include any additional text or explanations.


User Query:
{query}

Available Sections:
{sections}

Instructions:
- Pick only ONE section name from the list above.
- COPY the section name EXACTLY as written in the list (including hyphens, case, etc.)
- Return ONLY valid JSON in this format:

{{
  "selected_section": "<EXACT section name from above - copy it character by character>",
  "keywords": ["keyword1", "keyword2", "keyword3"]
}}

CRITICAL RULES:
- The "selected_section" must be copied EXACTLY from the "Available Sections" list
- Do NOT change capitalization, do NOT change hyphens to spaces
- Do NOT skip the section.
- NEVER invent new section names.
- Do NOT answer "Not sure" or similar.
- If the query is too vague, select the most general section like overview or introduction that seems relevant.
- If the query is about a specific topic, select the section that best matches that topic.
- If the query is about a specific task, select the section that best describes how to perform

Example: If the list contains "asset-management", you must return "asset-management", NOT "Asset Management"

Respond now:
""".strip()
    )

    chain = prompt | llm
    result = chain.invoke({"query": user_query, "sections": sections_list})
    print("\nAgent 1 Raw Output:\n", result.content)

    try:
        # Clean the result content - remove any markdown formatting
        content = result.content.strip()
        if content.startswith("```json"):
            content = content.replace("```json", "").replace("```", "").strip()
        elif content.startswith("```"):
            content = content.replace("```", "").strip()
            
        parsed = json.loads(content)
        # Add the XML path for the selected section
        selected_section = parsed.get("selected_section")
        
        # Try to find the best matching section using fuzzy matching
        matched_section = find_best_section_match(selected_section, SECTIONS_MAP)
        
        if matched_section:
            # Update the parsed result with the correctly matched section name
            parsed["selected_section"] = matched_section
            parsed["xml_path"] = SECTIONS_MAP[matched_section]
            if matched_section != selected_section:
                print(f"🔧 Fuzzy match: '{selected_section}' → '{matched_section}'")
            return parsed
        else:
            print(f"⚠️ Warning: No match found for section '{selected_section}'")
            return None
    except Exception as e:
        print(f"❌ Failed to parse Agent 1 response as JSON: {e}")
        return None


def find_best_section_match(selected_section, sections_map):
    """Find best match for section name using fuzzy matching"""
    # Try exact match first
    if selected_section in sections_map:
        return selected_section
    
    # Try case-insensitive match
    for section in sections_map:
        if section.lower() == selected_section.lower():
            return section
    
    # Try replacing spaces with hyphens and vice versa
    normalized_selected = selected_section.lower().replace(' ', '-')
    for section in sections_map:
        if section.lower().replace(' ', '-') == normalized_selected:
            return section
    
    # Try partial matching - check if any section contains the key words
    selected_words = set(selected_section.lower().replace('-', ' ').split())
    best_match = None
    best_score = 0
    
    for section in sections_map:
        section_words = set(section.lower().replace('-', ' ').split())
        common_words = selected_words.intersection(section_words)
        score = len(common_words) / max(len(selected_words), len(section_words))
        
        if score > best_score and score > 0.5:  # At least 50% word overlap
            best_score = score
            best_match = section
    
    return best_match


if __name__ == "__main__":
    query = input("Enter user query: ").strip()
    result = choose_section(query)

    if result:
        print(f"\n✅ Selected Section: {result['selected_section']}")
        print(f"🔑 Extracted Keywords: {result['keywords']}")
    else:
        print("❌ Agent 1 failed.")
