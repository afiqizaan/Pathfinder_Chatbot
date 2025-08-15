import os
import logging
from dotenv import load_dotenv
import chainlit as cl
from pydantic import SecretStr
import re
import qrcode
from io import BytesIO
from pathlib import Path

from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain_openai import AzureChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.text_splitter import CharacterTextSplitter
from langchain.prompts import PromptTemplate
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder

from document_loader import ComplianceDocumentLoader

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)

COI_FORM_URL = "https://forms.office.com/r/6QbegCsrBe"
GREETINGS = [
    'hello', 'hi', 'hey', 'good morning', 'good afternoon', 
    'good evening', 'how are you', 'thanks', 'thank you',
    'bye', 'goodbye', 'see you', 'nice to meet you'
]

FOCUS_AREAS = {
    "conflict of interest": ["coi", "conflict of interest"],
    "integrity due diligence": ["idd", "integrity due diligence"],
    "gifts & hospitality": ["gifts", "gift", "hospitality"],
    "code of conduct": ["coc", "code of conduct"],
    "anti-bribery & anti-corruption": ["ac", "anti corruption", "anti-bribery", "anti-corruption"],
}

# Abbreviation mapping for compliance terms
COMPLIANCE_ABBREVIATIONS = {
    # Anti-Corruption
    'ac': 'anti-corruption',
    'ac policy': 'anti-corruption policy',
    'anti corruption': 'anti-corruption',
    'coi': 'conflict of interest',
    'coc': 'code of conduct',    
    'idd': 'integrity due diligence',
    'edg': 'enterprise data governance',
    'bp': 'business partner',
    'bpm': 'business partner management',    
    'infosec': 'information security',
    'info sec': 'information security',
    'cyber security': 'cybersecurity',
    'corp disclosure': 'corporate disclosure',
    'corporate disclosure': 'corporate disclosure',
    'rpt': 'related party transactions',
    'related party': 'related party transactions',
    'g&h': 'gift and hospitality',
    'gifts': 'gift and hospitality',
    'hospitality': 'gift and hospitality',
    'whistleblower': 'whistleblowing',
    'whistle blowing': 'whistleblowing',
    'bcm': 'business continuity management',
    'business continuity': 'business continuity management',
    'erm': 'enterprise risk management',
    'enterprise risk': 'enterprise risk management',
    'iam': 'identity and access management',
    'access management': 'identity and access management',
    'cra': 'corruption risk assessment',
    'corruption risk': 'corruption risk assessment',
}

# Optional: Map specific document names to internal links
file_link_map= {
    "Anti-Bribery & Anti-Corruption/9.11 - AC Policy FAQs_July 2024_Final.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Anti-Bribery%20%26%20Anti-Corruption/9.11%20-%20AC%20Policy%20FAQs_July%202024_Final.pdf?csf=1&web=1&e=VkIFoI",
    "Anti-Bribery & Anti-Corruption/Anti-Corruption Policy_Version #2.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Anti-Bribery%20%26%20Anti-Corruption/Anti-Corruption%20Policy_Version%20%232.pdf?csf=1&web=1&e=hnzNrn",
    "Code of Conduct/Code of Conduct 2025.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Code%20of%20Conduct/Code%20of%20Conduct%202025.pdf?csf=1&web=1&e=UW2Auv",
    "Conflict of Interest/01. COI Process.pptx": "https://celcomo365.sharepoint.com/:p:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Conflict%20of%20Interest/01.%20COI%20Process.pptx?d=w99da90ab3e6c46598fa9579aa8e7be7e&csf=1&web=1&e=C0bEKR",
    "Gifts & Hospitality/Gift  Hospitality Guidance  FAQ_July 2024_v3_Final.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Gifts%20%26%20Hospitality/Gift%20%20Hospitality%20Guidance%20%20FAQ_July%202024_v3_Final.pdf?csf=1&web=1&e=J9QVRd",
    "Gifts & Hospitality/Events & Arrangements Form v3.0 (20250519).pptx": "https://celcomo365.sharepoint.com/:p:/r/sites/Compliance/Shared%20Documents/General/04.%20Compliance%20Focus%20Areas/04.%20Gifts,%20Events%20%26%20Arrangements/01.%20Info-Guide/Events%20%26%20Arrangements%20Form%20v3.0%20(20250519).pptx?d=w2379248ea05f451faf119757e878ccf7&csf=1&web=1&e=Cy3YC1",
    "Gifts & Hospitality/Politely Decline Acceptance No Gift Hospitality Template.docx": "https://celcomo365.sharepoint.com/:w:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Gifts%20%26%20Hospitality/Politely%20Decline%20Acceptance%20No%20Gift%20Hospitality%20Template.docx?d=we47d866a6f9340fcb87d4853f82ad8a9&csf=1&web=1&e=pe0Gdi",
    "Integrity Due Diligence/Business Partner Consequence Management_11 Jun 2024.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/Business%20Partner%20Consequence%20Management_11%20Jun%202024.pdf?csf=1&web=1&e=A8SPDa",
    "Integrity Due Diligence/Business Partner Management Manual_Updated Aug 2023.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/Business%20Partner%20Management%20Manual_Updated%20Aug%202023.pdf?csf=1&web=1&e=vIHUxg",
    "Integrity Due Diligence/Business Partner Management Policy_Updated Aug 2023.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/Business%20Partner%20Management%20Policy_Updated%20Aug%202023.pdf?csf=1&web=1&e=QabHIp",
    "Integrity Due Diligence/CRA Hands-On Guidance v3": "https://celcomo365.sharepoint.com/:p:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/CRA%20Hands-On%20Guidance%20v3.pptx?d=w3ec43b0eb5aa49aeabc7b670ebc7606a&csf=1&web=1&e=13rJue",
    "Integrity Due Diligence/IDD - The What and The Why.pptx": "https://celcomo365.sharepoint.com/:p:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/IDD%20-%20The%20What%20and%20The%20Why.pptx?d=wf1744128fd884e3fa05b0218375cfe16&csf=1&web=1&e=epHh0K",
    "Integrity Due Diligence/IDD Exemption List (Category) - Jul 2025.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/IDD%20Exemption%20List%20(Category)%20-%20Jul%202025.pdf?csf=1&web=1&e=INZgba",
    "Integrity Due Diligence/IDD Process v0.2.pptx": "https://celcomo365.sharepoint.com/:p:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/IDD%20Process%20v0.2.pptx?d=w33e4019d28fe44c6928cddae6351dcf2&csf=1&web=1&e=xKmJkL",
    "Integrity Due Diligence/Integrity Due Diligence - Knowledge Base 20240110 v1.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/Integrity%20Due%20Diligence%20-%20Knowledge%20Base%2020240110%20v1.pdf?csf=1&web=1&e=gL7aXn",
    "Integrity Due Diligence/Steps to Request for CRA Access.pdf": "https://celcomo365.sharepoint.com/:b:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence/Steps%20to%20Request%20for%20CRA%20Access.pdf?csf=1&web=1&e=tJVpCT",
}
# Add this after imports, before main logic
CATEGORY_LINKS = {
    "gifts & hospitality": {
        "url": "https://celcomdigi.workvivo.com/pages/268/gifts-hospitality",
        "keywords": ["gifts", "gift", "hospitality", "gift & hospitality", "gifts and hospitality", "gifts & hospitality", "gift policy"]
    },
    "related party transaction guide": {
        "url": "https://celcomdigi.workvivo.com/pages/268/related-party-transaction-guide",
        "keywords": ["related party", "rpt", "related party transaction", "related party transaction guide"]
    },
    "conflict of interest": {
        "url": "https://celcomdigi.workvivo.com/pages/268/conflict-of-interest",
        "keywords": ["conflict of interest", "coi", "coi policy", "coi process"]
    },
    "compliance newsletters": {
        "url": "https://celcomdigi.workvivo.com/pages/268/compliance-newsletters",
        "keywords": ["compliance newsletter", "compliance newsletters", "newsletter", "newsletters"]
    },
    "code of conduct": {
        "url": "https://celcomdigi.workvivo.com/pages/268/code-of-conduct--2",
        "keywords": ["code of conduct", "coc", "conduct code", "coc policy"]
    },
    "policies & manuals": {
        "url": "https://celcomdigi.workvivo.com/pages/268/policies-manuals",
        "keywords": ["policy", "policies", "manual", "manuals", "policies & manuals", "policy manual", "business partner policy"]
    },
    "limits of authority": {
        "url": "https://celcomdigi.workvivo.com/pages/268/limits-of-authority",
        "keywords": ["limits of authority", "loa", "authority limits", "loa policy"]
    },
    "integrity due diligence": {
        "url": "https://celcomo365.sharepoint.com/:f:/r/sites/ComplianceTransformation417/Shared%20Documents/General/A5.%20Project%20Pathfinder/01.%20Pathfinder%20Subjects/Integrity%20Due%20Diligence?csf=1&web=1&e=E3gBZ3",
        "keywords": ["integrity due diligence", "idd", "authority limits", "loa policy"]
    },
}

# Vague question patterns and their expansions
VAGUE_PATTERNS = {
    r'\bwhat\s+about\s+([\w\s&-]+)\b': 'What are the requirements for {0}?',
    r'\btell\s+me\s+about\s+([\w\s&-]+)\b': 'What are the key points about {0}?',
    r'\bhow\s+to\s+([\w\s&-]+)\b': 'What is the process for {0}?',
    r'\b([\w\s&-]+)\s+policy\b': 'What are the requirements in the {0} policy?',
    r'\b([\w\s&-]+)\s+procedure\b': 'What is the procedure for {0}?',
    r'\b([\w\s&-]+)\s+process\b': 'What is the process for {0}?',
}

# ==== IDD Exemption List helpers ====

# This must match your loader's metadata["source"] (relative path)
IDD_EXEMPT_SOURCE = "Integrity Due Diligence/IDD Exemption List (Category) - Jul 2025.pdf"

def normalize_source_key(src: str) -> str:
    return (src or "").replace("\\", "/").strip()

def build_filtered_retriever_for_source(source_key: str):
    """Limit retrieval to chunks from a single doc by exact source match."""
    if not compliance_loader.vectorstore:
        return None
    try:
        from langchain_community.vectorstores import FAISS
        if isinstance(compliance_loader.vectorstore, FAISS):
            return compliance_loader.vectorstore.as_retriever(
                search_kwargs={"k": 50, "filter": {"source": source_key}}
            )
    except Exception as e:
        logger.warning(f"Filter retriever unavailable: {e}")
    return None

def extract_idd_categories(text: str) -> list[str]:
    """Heuristically pull the numbered category names out of the table-ish text."""
    import re
    cand = set()

    # e.g. "1. Global Frame Agreements (GFAs)"
    for _, title in re.findall(r"(?:^|\n)\s*(\d{1,2})\.\s+([^\n]+)", text):
        t = title.strip().rstrip(":-•")
        if t:
            cand.add(t)

    # handle broken line-wrapped numbering
    lines = [ln.strip() for ln in text.splitlines()]
    for i, ln in enumerate(lines):
        if re.match(r"^\d{1,2}\.\s*$", ln) and i + 1 < len(lines):
            t = lines[i+1].strip().rstrip(":-•")
            if t and not re.match(r"^(No\.|Category|Nature of|Justification)", t, re.I):
                cand.add(t)

    return sorted(cand, key=str.lower)

def render_idd_exemption_answer(docs: list, user_question: str) -> str:
    # Join all chunks from the right doc
    full = "\n\n".join(getattr(d, "page_content", "") for d in docs if getattr(d, "page_content", "").strip())
    cats = extract_idd_categories(full)

    if cats:
        bullets = "\n".join(f"- {c}" for c in cats)
        answer = (
            "Here’s the **Integrity Due Diligence (IDD) Exemption List** of categories from the source document:\n\n"
            f"{bullets}\n\n"
            "These categories are exempt from IDD screening due to low risk or specific handling criteria noted in the policy."
        )
    else:
        answer = ("I found the **IDD Exemption List** document but couldn’t reliably parse the full category list. "
                  "Please open the source PDF for the authoritative list.")

    # source link (your file_link_map keys are filenames — good)
    link = file_link_map.get(IDD_EXEMPT_SOURCE)
    if link:
        answer += f"\n\n[View the full PDF]({link})"

    answer += "\n\nIf you’re assessing a specific transaction, tell me what it is and I’ll check if it fits a category."
    return answer

def detect_focus_area(query):
    q = query.lower()
    for topic, keywords in FOCUS_AREAS.items():
        for k in keywords:
            if k in q:
                return topic
    return None

def preprocess_query(query: str) -> str:
    """Expand compliance abbreviations in the user query."""
    processed_query = query
    for abbr, full in COMPLIANCE_ABBREVIATIONS.items():
        pattern = r'\b' + re.escape(abbr) + r'\b'
        processed_query = re.sub(pattern, full, processed_query, flags=re.IGNORECASE)
    return processed_query

def find_idd_exemption_chunk(docs):
    for doc in docs:
        # simple: look for a chunk with a heading matching "exemption list"
        if "exemption list" in doc.page_content.lower():
            return doc.page_content
    return None

def is_coi_declaration_form_request(query: str) -> bool:
    # Only trigger for explicit requests to access/fill/submit/declare/report/make the form or QR code
    patterns = [
        r"(access|open|get|fill|submit|show|provide|scan|link|qr|declare|report|make).*(conflict of interest|coi).*(form|declaration)?",
        r"(conflict of interest|coi).*(access|open|get|fill|submit|show|provide|scan|link|qr|declare|report|make).*(form|declaration)?",
        r"(conflict of interest|coi).*(qr|link|declare|report|make)",
        r"(qr|link|declare|report|make).*(conflict of interest|coi)",
        r"(conflict of interest|coi).*declaration.*(link|form|qr|scan|access|open|get|fill|submit|show|provide|declare|report|make)",
        r"(link|form|qr|scan|access|open|get|fill|submit|show|provide|declare|report|make).*(conflict of interest|coi).*declaration",
        # New: catch general intent to declare/report/make COI
        r"(how do i|i want to|i need to|can i|should i|where do i|how can i).*(declare|report|make|submit).*(conflict of interest|coi)",
        r"(declare|report|make|submit).*(conflict of interest|coi)",
        r"(conflict of interest|coi).*(declare|report|make|submit)"
    ]
    query = query.lower()
    return any(re.search(p, query) for p in patterns)

def generate_qr_code_image(url: str):
    from io import BytesIO
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill='black', back_color='white')
    buf = BytesIO()
    img.get_image().save(buf, format='PNG')
    buf.seek(0)
    return buf

# -- Azure OpenAI setup --
required_env_vars = [
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_DEPLOYMENT_NAME",
    "AZURE_OPENAI_API_VERSION",
]
for var in required_env_vars:
    if not os.getenv(var):
        raise EnvironmentError(f"Missing required Azure OpenAI env var: {var}")

llm = AzureChatOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    api_key=os.environ["AZURE_OPENAI_API_KEY"]
)

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
logger.info("Using HuggingFace embeddings")

compliance_loader = ComplianceDocumentLoader(embeddings=embeddings)
global_retriever = None
loaded_documents = []

# After loader init and KB build:
docs = compliance_loader.load_documents()
for doc in docs:
    if "IDD Exemption List" in doc.metadata.get("source", ""):
        print("----")
        print(doc.page_content[:2000])

# Custom prompt template for compliance questions
COMPLIANCE_PROMPT_TEMPLATE = """You are a helpful and proactive compliance assistant for a large organization. You have access to the organization's compliance documents, including policies, procedures, newsletters, and other guidance materials.

Use only the following context — which comes from a single policy or compliance document — to answer the user's question.
If the context doesn't seem to match the question well, explain that you're unsure or that more information may be needed.
After giving your answer, if appropriate, offer a follow-up suggestion or action to help the user proceed — such as reviewing a related topic, declaring a compliance matter, or contacting the compliance team.
If the user is writing nonsense or asking questions that are not related to compliance, politely decline to answer and say you don't know or understand.

When answering:
1. Be specific and reference the policy, manual, procedure, or documents when possible
2. Explain abbreviations (like COI, IDD, COC) clearly
3. Offer practical, actionable guidance — including how to declare, report, or check compliance matters
4. If the question is vague, give general information and ask a clarifying follow-up
5. End with a helpful suggestion if it makes sense
6. If the answers to the questions cannot be found in the documents, you can answer with your general knowledge but don't make up information
7. Keep the tone professional, clear, and user-friendly

Context:
{context}

Question: {question}

Helpful Answer:"""

compliance_prompt = PromptTemplate(
    template=COMPLIANCE_PROMPT_TEMPLATE,
    input_variables=["context", "question"]
)

def preprocess_query(query: str) -> str:
    """Preprocess user query to handle abbreviations and vague questions, but do not expand greetings or general conversation."""
    original_query = query.lower().strip()
    greetings = [
        'hello', 'hi', 'hey', 'good morning', 'good afternoon', 
        'good evening', 'how are you', 'thanks', 'thank you',
        'bye', 'goodbye', 'see you', 'nice to meet you'
    ]
    if original_query in greetings:
        return original_query  # Don't expand greetings

    processed_query = original_query
    # Step 1: Expand abbreviations
    for abbrev, full_term in COMPLIANCE_ABBREVIATIONS.items():
        pattern = r'\b' + re.escape(abbrev) + r'\b'
        processed_query = re.sub(pattern, full_term, processed_query, flags=re.IGNORECASE)
    # Step 2: Expand vague question patterns
    for pattern, template in VAGUE_PATTERNS.items():
        match = re.search(pattern, processed_query, re.IGNORECASE)
        if match:
            captured_term = match.group(1)
            expanded_question = template.format(captured_term)
            processed_query = expanded_question
            break
    # Step 3: Add context for very short queries
    if len(processed_query.split()) <= 2:
        for abbrev, full_term in COMPLIANCE_ABBREVIATIONS.items():
            if processed_query.lower() in abbrev.lower() or abbrev.lower() in processed_query.lower():
                processed_query = f"What are the requirements for {full_term}?"
                break
    # Step 4: Add compliance context for general terms
    compliance_terms = ['policy', 'procedure', 'process', 'requirement', 'guideline']
    if any(term in processed_query for term in compliance_terms):
        if 'what' not in processed_query and 'how' not in processed_query:
            processed_query = f"What are the requirements for {processed_query}?"
    logger.info(f"Query preprocessing: '{original_query}' -> '{processed_query}'")
    return processed_query

def get_session_memory(session_id):
    if not hasattr(get_session_memory, "memories"):
        get_session_memory.memories = {}
    if session_id not in get_session_memory.memories:
        get_session_memory.memories[session_id] = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
    return get_session_memory.memories[session_id]

def get_session_chain(session_id):
    if not hasattr(get_session_chain, "chains"):
        get_session_chain.chains = {}
    return get_session_chain.chains.get(session_id)

def set_session_chain(session_id, chain):
    if not hasattr(get_session_chain, "chains"):
        get_session_chain.chains = {}
    get_session_chain.chains[session_id] = chain

def initialize_knowledge_base():
    global global_retriever, loaded_documents
    logger.info("Initializing compliance knowledge base...")
    vectorstore = compliance_loader.load_knowledge_base()
    if vectorstore:
        global_retriever = compliance_loader.get_retriever(k=5)
        loaded_documents = compliance_loader.list_loaded_documents()
        logger.info(f"Knowledge base initialized with {len(loaded_documents)} documents")
        return True
    else:
        logger.error("Failed to initialize knowledge base")
        return False

def normpath(path: str) -> str:
    # Always use forward slashes for matching
    return path.replace("\\", "/")

@cl.on_chat_start
async def on_chat_start():
    success = initialize_knowledge_base()
    if success and loaded_documents:
        await cl.Message(content="Welcome! I'm Pathfinder, your AI compliance assistant.").send()
    else:
        await cl.Message(
            content=(
                "⚠️ **Compliance FAQ Chatbot**\n\n"
                "No compliance documents found in the `compliance_docs` directory.\n"
                "Please add your compliance documents (PDF, Word, PowerPoint) to the `compliance_docs` folder and restart the application."
            )
        ).send()


@cl.on_message
async def handle_message(message: cl.Message):
    logger.info(f"Received message: {message.content}")
    session_id = getattr(message, 'session_id', 'default')
    memory = get_session_memory(session_id)
    qa_chain = get_session_chain(session_id)
    raw_query = message.content.strip()
    query = preprocess_query(raw_query)
    focus_area = detect_focus_area(query)

    # --- Targeted intercept for IDD Exemption List ---
    q_l = message.content.lower()
    if "idd exemption" in q_l or ("exemption" in q_l and "idd" in q_l):
        src_key = IDD_EXEMPT_SOURCE  # metadata["source"] is filename in your loader
        special_ret = build_filtered_retriever_for_source(src_key)

        if special_ret:
            try:
                special_docs = special_ret.get_relevant_documents("list all exemption categories and headings")
            except Exception as e:
                logger.warning(f"Filtered retriever failed: {e}")
                special_docs = []
        else:
            # fallback: scan all loaded docs (from disk)
            all_docs = compliance_loader.load_documents()
            special_docs = [d for d in all_docs if normalize_source_key(d.metadata.get("source")) == src_key]

        idd_answer = render_idd_exemption_answer(special_docs, message.content)
        await cl.Message(content=idd_answer).send()
        return



    # COI form shortcut
    if is_coi_declaration_form_request(query):
        qr_buf = generate_qr_code_image(COI_FORM_URL)
        await cl.Message(
            content=(
                "📝 **Conflict of Interest Declaration**\n\n"
                f"To declare a conflict of interest, please fill out the [COI Declaration Form]({COI_FORM_URL}).\n\n"
                "You can also scan the QR code below to access the form directly:"
            ),
            elements=[
                cl.Image(name="COI Declaration QR", content=qr_buf.read(), display="inline")
            ]
        ).send()
        return

    if query.lower() in GREETINGS:
        await cl.Message(content="Hello! 👋 How can I help you with compliance, policies, or procedures today?").send()
        return

    # Simple commands
    if query.lower() == "help":
        await cl.Message(content="Type your compliance question, e.g. 'COI process?' or 'What is IDD?'").send()
        return
    elif query.lower() == "list":
        doc_list = "\n".join(f"- {doc}" for doc in sorted(loaded_documents))
        await cl.Message(content=f"📚 **Available Documents:**\n\n{doc_list}").send()
        return
    elif query.lower() == "clear":
        if hasattr(get_session_memory, "memories"):
            if session_id in get_session_memory.memories:
                del get_session_memory.memories[session_id]
        if hasattr(get_session_chain, "chains"):
            if session_id in get_session_chain.chains:
                del get_session_chain.chains[session_id]
        await cl.Message(content="🔄 Conversation history cleared!").send()
        return

    # Main Q&A
    if not qa_chain:
        qa_chain = ConversationalRetrievalChain.from_llm(
            llm=llm,
            retriever=global_retriever,
            memory=memory,
            verbose=True,
            return_source_documents=True,
            combine_docs_chain_kwargs={"prompt": compliance_prompt}
        )
        set_session_chain(session_id, qa_chain)

    try:
        result = qa_chain.invoke({"question": query})
        answer = result.get('answer', 'No answer generated')
        source_documents = result.get('source_documents', [])
        if source_documents:
            for idx, doc in enumerate(source_documents):
                logger.info(f"\n--- CONTEXT CHUNK {idx+1} (from {doc.metadata.get('source')}) ---\n{doc.page_content[:1000]}")

        # Only keep docs from the correct topic/folder if detected
        if focus_area:
            filtered_docs = [doc for doc in source_documents if doc.metadata.get("topic", "").lower() == focus_area]
            if filtered_docs:
                source_documents = filtered_docs
                answer += f"\n\n_Note: Only referencing documents from '{focus_area.title()}' section._"

        # Add up to 3 document links
        links = []
        for doc in source_documents:
            name = doc.metadata.get("source")
            if not name:
                continue
            norm_name = normpath(name)
            if norm_name in file_link_map and norm_name not in links:
                links.append(f"[{Path(name).name}]({file_link_map[norm_name]})")
            if len(links) == 3:
                break
        if links:
            answer += "\n\nRelated Document(s): " + ", ".join(links)


        # Add Workvivo/category link for this area
        if focus_area:
            for cat, data in CATEGORY_LINKS.items():
                if focus_area in data["keywords"]:
                    link_str = f"More info: [{cat.title()}]({data['url']})"
                    if link_str not in answer:
                        answer += f"\n\n{link_str}"
                    break

        await cl.Message(content=answer).send()

    except Exception as e:
        await cl.Message(
            content=f"❌ Error processing your question: {str(e)}\n\n"
            "Please try rephrasing your question or contact support if the issue persists."
        ).send()
        logger.error(f"Error during Q&A: {e}")


@cl.on_chat_end
async def on_chat_end():
    logger.info("Chat session ended")