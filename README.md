# Motadata AI Chatbot

An intelligent documentation assistant designed to help users navigate and query Motadata ServiceOps and AIOps documentation. This project utilizes a multi-agent Large Language Model (LLM) pipeline to ensure high accuracy and context-aware responses.

## 🚀 Features

- **Multi-Agent Architecture**: Splits the retrieval process into routing, selection, and generation for better precision.
- **Hybrid LLM Support**: Leverages **Google Gemini 2.5 Flash** for routing and generation, and **Groq Llama 3** for high-speed page selection.
- **XML-Based Retrieval**: Parses structured XML documentation files directly to maintain hierarchy and context.
- **Modern UI**: A responsive, glassmorphism-styled web interface built with **Tailwind CSS**.
- **Context Awareness**: Retrieves and synthesizes information from multiple related pages (siblings) to provide comprehensive answers.

## 🛠️ Tech Stack

- **Backend**: Python, Flask
- **AI/LLM Framework**: LangChain
- **Models**:
  - Google Gemini 2.5 Flash (Agent 1 & 3)
  - Llama 3 70B via Groq (Agent 2)
- **Frontend**: HTML5, Tailwind CSS (via CDN), Bleach (HTML Sanitization)
- **Data Source**: Hierarchical XML documentation

## 📂 Project Structure

```
MotadataChatbot/
├── final_agents/              # Core application logic
│   ├── agent1_section_router.py   # Agent 1: Routes query to the correct doc section
│   ├── agent2_page_selector.py    # Agent 2: Selects the specific page within the section
│   ├── agent3_answer_generator.py # Agent 3: Generates the final answer
│   ├── app.py                     # Flask web server entry point
│   ├── main.py                    # CLI pipeline runner (for testing)
│   ├── utils.py                   # Helper functions (Markdown rendering, etc.)
│   └── templates/
│       └── index.html             # Chatbot UI
├── final_source/              # Documentation Source Files
│   ├── aiops/                 # AIOps XML data
│   └── serviceops/            # ServiceOps XML data
├── .env                       # API Credentials
└── README.md                  # Project Documentation
```

## ⚙️ Architecture

The chatbot follows a 3-step pipeline:

1.  **Agent 1 (Section Router)**:
    *   **Input**: User Query.
    *   **Action**: Analyzes the query and matches it to one of the high-level sections in the documentation map.
    *   **Output**: Selected Section Name, Keywords, XML Path.

2.  **Agent 2 (Page Selector)**:
    *   **Input**: User Query + Selected Section + Keywords.
    *   **Action**: Looks at the hierarchy of pages within that section and selects the most relevant page (and its siblings).
    *   **Output**: Selected Page Title + Sibling Pages (up to 3 most similar pages).

3.  **Agent 3 (Answer Generator)**:
    *   **Input**: Query + Selected Page + Sibling Pages + Section Name.
    *   **Action**: Reads the full content of the selected pages and generates a concise, accurate answer using the documentation context.
    *   **Output**: Final Markdown Response.

## 📊 Workflow Flowchart

```mermaid
flowchart TD
    Start([User Submits Query]) --> WebUI[Web Interface<br/>Flask App]
    WebUI --> MainPipeline[main.py<br/>run_pipeline]
    
    MainPipeline --> Agent1Start[Agent 1: Section Router<br/>Gemini 2.5 Flash]
    
    Agent1Start --> LoadSections[Load Sections Map<br/>from final_source/]
    LoadSections --> SectionsList[Available Sections:<br/>AIOps & ServiceOps]
    
    SectionsList --> A1LLM[LLM Analysis:<br/>1. Analyze Query<br/>2. Match to Section<br/>3. Extract Keywords]
    
    A1LLM --> A1JSON{Parse JSON<br/>Response}
    A1JSON -->|Invalid JSON| A1Fail[Agent 1 Failed]
    A1Fail --> ErrorResponse[Return Error Message]
    
    A1JSON -->|Valid JSON| FuzzyMatch[Fuzzy Matching:<br/>Find Best Section]
    FuzzyMatch --> A1Output[Output:<br/>- Selected Section<br/>- Keywords<br/>- XML Path]
    
    A1Output --> Agent2Start[Agent 2: Page Selector<br/>Groq Compound]
    
    Agent2Start --> ParseXML[Parse XML File:<br/>sections_hierarchy_with_headings.xml]
    ParseXML --> FindPages[Find Pages in Section<br/>with Metadata:<br/>- Level<br/>- Header Count<br/>- Sibling Pages]
    
    FindPages --> PagesCheck{Pages<br/>Found?}
    PagesCheck -->|No| UseSection[Use Section Name<br/>as Page Title]
    PagesCheck -->|Yes| FormatPages[Format Page List<br/>with Metadata]
    
    FormatPages --> A2LLM[LLM Selection:<br/>Choose Best Page<br/>Based on:<br/>- Query Match<br/>- Level Depth<br/>- Header Count]
    
    A2LLM --> ResolveToPage[Resolve Section<br/>to Actual Page]
    
    ResolveToPage --> ResolutionCheck{Page<br/>Resolved?}
    ResolutionCheck -->|No| Fallback[Fallback:<br/>Select Page with<br/>Highest Level &<br/>Most Headers]
    ResolutionCheck -->|Yes| SelectSiblings[Select Sibling Pages:<br/>Top 3 Most Similar<br/>by Level & Headers]
    
    Fallback --> SelectSiblings
    UseSection --> A2Output
    SelectSiblings --> A2Output[Output:<br/>- Selected Page<br/>- Sibling Pages List]
    
    A2Output --> Agent3Start[Agent 3: Answer Generator<br/>Gemini 2.5 Flash]
    
    Agent3Start --> LoadContent[Load Page Content<br/>from hierarchy_with_headers_filtered.xml]
    LoadContent --> LimitPages[Limit to MAX_SIBLING_PAGES<br/>Default: 3]
    
    LimitPages --> ContentLoop{For Each<br/>Page}
    ContentLoop --> ExtractContent[Extract Content:<br/>All nested Content tags]
    ExtractContent --> AddToContext[Add to Combined Context:<br/>Page: Title<br/>Content Text]
    
    AddToContext --> MorePages{More<br/>Pages?}
    MorePages -->|Yes| ContentLoop
    MorePages -->|No| CheckLength{Context<br/>Length Check}
    
    CheckLength -->|> 8000 words| Truncate[Truncate to 8000 words<br/>Add truncation notice]
    CheckLength -->|≤ 8000 words| BuildPrompt[Build Generation Prompt:<br/>- Section Name<br/>- User Query<br/>- Combined Context]
    
    Truncate --> BuildPrompt
    
    BuildPrompt --> A3LLM[LLM Generation:<br/>Generate Answer<br/>Using Context Only<br/>No Hallucination]
    
    A3LLM --> A3Error{LLM<br/>Error?}
    A3Error -->|Yes| ErrorMsg[Return Error Message]
    A3Error -->|No| MarkdownAnswer[Markdown Answer]
    
    MarkdownAnswer --> UtilsRender[utils.py:<br/>render_markdown_to_html]
    
    UtilsRender --> PreProcess[Pre-Processing:<br/>1. Fix broken bold<br/>2. Convert *Text: to headers<br/>3. Fix list spacing<br/>4. Clean inline stars]
    
    PreProcess --> ConvertMD[Convert Markdown to HTML:<br/>- Code highlighting<br/>- Tables<br/>- Lists<br/>- Headers]
    
    ConvertMD --> Sanitize[Bleach Sanitization:<br/>Clean HTML<br/>Allow safe tags only]
    
    Sanitize --> FinalHTML[Clean HTML Response]
    
    FinalHTML --> ReturnToWeb[Return to Flask]
    ReturnToWeb --> DisplayUI[Display in Web UI:<br/>Formatted Answer]
    
    ErrorResponse --> DisplayUI
    ErrorMsg --> DisplayUI
    
    DisplayUI --> End([User Receives Answer])
    
    style Start fill:#4988C4,stroke:#0F2854,stroke-width:3px,color:#fff
    style End fill:#4988C4,stroke:#0F2854,stroke-width:3px,color:#fff
    style Agent1Start fill:#1C4D8D,stroke:#0F2854,stroke-width:2px,color:#fff
    style Agent2Start fill:#1C4D8D,stroke:#0F2854,stroke-width:2px,color:#fff
    style Agent3Start fill:#1C4D8D,stroke:#0F2854,stroke-width:2px,color:#fff
    style A1Fail fill:#ff6b6b,stroke:#c92a2a,stroke-width:2px,color:#fff
    style ErrorResponse fill:#ff6b6b,stroke:#c92a2a,stroke-width:2px,color:#fff
    style ErrorMsg fill:#ff6b6b,stroke:#c92a2a,stroke-width:2px,color:#fff
    style FinalHTML fill:#51cf66,stroke:#2f9e44,stroke-width:2px,color:#fff
```

### Workflow Explanation

#### **1. User Input & Web Interface**
- User submits a query through the Flask web interface ([app.py](final_agents/app.py))
- The query is passed to the main pipeline orchestrator ([main.py](final_agents/main.py))

#### **2. Agent 1: Section Router** ([agent1_section_router.py](final_agents/agent1_section_router.py))
- **Purpose**: Route the query to the correct documentation section
- **LLM**: Google Gemini 2.5 Flash (temperature=0 for consistency)
- **Process**:
  1. Loads all available sections from `final_source/` (AIOps & ServiceOps)
  2. Sends query + section list to LLM for analysis
  3. LLM returns JSON with selected section and keywords
  4. Performs fuzzy matching to handle naming variations (spaces vs hyphens, case sensitivity)
  5. Adds XML path for the selected section
- **Output**: `{selected_section, keywords, xml_path}`
- **Error Handling**: Returns None if JSON parsing fails or no match found

#### **3. Agent 2: Page Selector** ([agent2_page_selector.py](final_agents/agent2_page_selector.py))
- **Purpose**: Select the most relevant page within the section
- **LLM**: Groq Compound (Llama 3 70B via Groq for high-speed inference)
- **Process**:
  1. Parses `sections_hierarchy_with_headings.xml` to build section hierarchy
  2. Finds all pages in the selected section with metadata:
     - Level (depth in hierarchy)
     - Header count (indicates detail level)
     - Page titles
  3. If no pages found, uses section name as page title
  4. If pages exist, formats them with metadata and asks LLM to choose
  5. LLM selects best page based on query relevance, level depth, and header count
  6. Resolves section names to actual page titles
  7. Implements fallback: if resolution fails, selects page with highest level + most headers
  8. Identifies sibling pages: top 3 most similar by level and header count
- **Output**: `{selected_page, sibling_pages[]}`
- **Smart Features**:
  - Prefers deeper-level pages for specific queries
  - Uses shallow pages only for general/overview queries
  - Similarity scoring for sibling selection

#### **4. Agent 3: Answer Generator** ([agent3_answer_generator.py](final_agents/agent3_answer_generator.py))
- **Purpose**: Generate the final answer using page content
- **LLM**: Google Gemini 2.5 Flash (temperature=0)
- **Process**:
  1. Determines content XML path: `hierarchy_with_headers_filtered.xml`
  2. Limits pages to load: MAX_SIBLING_PAGES (default: 3)
  3. Loads content for each page:
     - Extracts all nested `<Content>` tags
     - Handles case-insensitive matching
     - Falls back to fuzzy section matching
  4. Combines all page contents with clear separators
  5. Checks context length (max 8000 words to prevent timeout)
  6. Truncates if necessary with notice
  7. Sends to LLM with strict instructions:
     - Use only provided content
     - Do not hallucinate or guess
     - Be honest if info is incomplete
- **Output**: Markdown-formatted answer
- **Safety Features**:
  - Context length validation
  - Content truncation with user notice
  - Error handling for LLM failures

#### **5. Markdown Processing & HTML Rendering** ([utils.py](final_agents/utils.py))
- **Purpose**: Convert LLM's markdown to clean, safe HTML
- **Process**:
  1. **Pre-processing fixes** (handles common LLM formatting errors):
     - Fixes broken bold: `Type* *` → `**Type**`
     - Converts `*Text:` to proper headers: `### Text`
     - Fixes list spacing: ensures `* ` format
     - Cleans inline stray stars
     - Ensures bullet points on new lines
  2. **Markdown to HTML conversion**:
     - Fenced code blocks with syntax highlighting
     - Tables, headers, lists
     - Bold, italic, links
  3. **HTML Sanitization** (Bleach):
     - Allows only safe HTML tags
     - Removes potentially malicious code
     - Preserves formatting and structure
- **Output**: Clean, styled HTML for display

#### **6. Response Display**
- Flask returns JSON with HTML answer
- Web UI displays formatted response
- Error messages clearly shown if any agent fails

## 🔧 Setup & Installation

### Prerequisites

*   Python 3.10+
*   Google Gemini API Key
*   Groq API Key

### Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd MotadataChatbot
    ```

2.  **Install Dependencies:**
    This project uses `pipenv` (implied) or standard pip.
    ```bash
    pip install flask langchain langchain-google-genai langchain-groq python-dotenv markdown bleach lxml
    ```

3.  **Configure Environment Variables:**
    Create a `.env` file in the root directory:
    ```env
    GOOGLE_API_KEY=your_google_api_key
    GROQ_API_KEY=your_groq_api_key
    ```

4.  **Run the Application:**
    Navigate to the agents directory and start the Flask app.
    ```bash
    cd final_agents
    python app.py
    ```

5.  **Access the UI:**
    Open your browser and navigate to `http://localhost:5001`.

## 🎨 UI Customization

The frontend uses a custom **Blue/Teal Glassmorphism** theme defined in `templates/index.html`.
- **Primary Colors**: Deep Navy (`#0F2854`), Medium Blue (`#1C4D8D`), Light Blue (`#4988C4`).
- **Text**: Pale Ice (`#BDE8F5`) for high contrast.
- **Markdown Support**: Includes robust markdown parsing for headers, lists, code blocks, and tables.

## 🤝 Contributing

1.  Fork the repository.
2.  Create a feature branch.
3.  Commit your changes.
4.  Push to the branch.
5.  Open a Pull Request.
