import time
import agent1_section_router as agent1
import agent2_page_selector as agent2
import agent3_answer_generator as agent3

def run_pipeline(user_query, verbose=True):
    """Full pipeline: Agent 1 → Agent 2 → Agent 3"""
    if verbose:
        print("\n" + "=" * 50)
        print(f"🚀 Test Query: {user_query}")

    pipeline_start = time.time()

    # Agent 1
    t1 = time.time()
    agent1_result = agent1.choose_section(user_query)
    t2 = time.time()
    if verbose:
        print(f"⏱️ Agent 1 Time: {t2 - t1:.2f} seconds")

    if not agent1_result:
        if verbose:
            print("❌ Agent 1 failed. Skipping this query.")
        return "❌ Agent 1 failed to route your query."

    section = agent1_result['selected_section']
    keywords = agent1_result['keywords']
    xml_path = agent1_result['xml_path']
    if verbose:
        print(f"✅ Agent 1 Selected Section: {section}")
        print(f"✅ Agent 1 Extracted Keywords: {keywords}")

    # Agent 2
    t1 = time.time()
    agent2_result = agent2.choose_page(user_query, section, xml_path, keywords)
    t2 = time.time()
    if verbose:
        print(f"⏱️ Agent 2 Time: {t2 - t1:.2f} seconds")

    if not agent2_result:
        if verbose:
            print("❌ Agent 2 failed. Skipping this query.")
        return "❌ Agent 2 failed to select a page."

    selected_page = agent2_result['selected_page']
    sibling_pages = agent2_result['sibling_pages']
    if verbose:
        print(f"✅ Agent 2 Selected Page: {selected_page}")

    # Agent 3
    t1 = time.time()
    answer = agent3.generate_answer(section, selected_page, sibling_pages, user_query, xml_path)
    t2 = time.time()
    if verbose:
        print(f"⏱️ Agent 3 Time: {t2 - t1:.2f} seconds")
        print(answer)  # ← Just show output plainly for now

    pipeline_end = time.time()
    if verbose:
        print(f"⏱️ Total Pipeline Time: {pipeline_end - pipeline_start:.2f} seconds")

    return answer

def run_pipeline_for_flask(user_query):
    """Minimal pipeline runner for Flask (verbose ON for debugging)."""
    return run_pipeline(user_query, verbose=True)

def main():
    """Main CLI tester"""
    test_queries = [
        "How do I integrate external systems with ServiceOps?",
        "Steps to upgrade the server?",
        "Where can I find information about asset discovery automation?",
        "How can I manage API connections for asset tracking?",
        "Tell me about patching in offline networks.",
        "How to configure the connection limits?",
        "Explain how to tag and track assets effectively.",
        "Where do I find general information about reports and dashboards?",
        "How to reset my admin password?",
        "Best way to bulk-install agents on Windows devices?"
    ]

    for query in test_queries:
        run_pipeline(query)

if __name__ == "__main__":
    main()
