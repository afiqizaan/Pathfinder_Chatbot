# fastapi_app.py
import os
import logging
import re
from typing import Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from langchain.prompts import PromptTemplate
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain_openai import AzureChatOpenAI
from document_loader import ComplianceDocumentLoader

# -----------------------------
# Environment & Logging
# -----------------------------
load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("fastapi_app")

# -----------------------------
# Config – fill these as needed
# -----------------------------
COI_FORM_URL = "https://forms.office.com/r/6QbegCsrBe"

# Optional: map document "source" (metadata) to a shareable URL.
# Use keys that match your loader's metadata["source"] (often the filename).
FILE_LINK_MAP: Dict[str, str] = {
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

# Abbreviation mapping for compliance terms
COMPLIANCE_ABBREVIATIONS = {
    "ac": "anti-corruption",
    "ac policy": "anti-corruption policy",
    "anti corruption": "anti-corruption",
    "coi": "conflict of interest",
    "coc": "code of conduct",
    "idd": "integrity due diligence",
    "edg": "enterprise data governance",
    "bp": "business partner",
    "bpm": "business partner management",
    "infosec": "information security",
    "info sec": "information security",
    "cyber security": "cybersecurity",
    "corp disclosure": "corporate disclosure",
    "corporate disclosure": "corporate disclosure",
    "rpt": "related party transactions",
    "related party": "related party transactions",
    "g&h": "gift and hospitality",
    "gifts": "gift and hospitality",
    "hospitality": "gift and hospitality",
    "whistleblower": "whistleblowing",
    "whistle blowing": "whistleblowing",
    "bcm": "business continuity management",
    "business continuity": "business continuity management",
    "erm": "enterprise risk management",
    "enterprise risk": "enterprise risk management",
    "iam": "identity and access management",
    "access management": "identity and access management",
    "cra": "corruption risk assessment",
    "corruption risk": "corruption risk assessment",
}

VAGUE_PATTERNS = {
    r"\bwhat\s+about\s+([\w\s&-]+)\b": "What are the requirements for {0}?",
    r"\btell\s+me\s+about\s+([\w\s&-]+)\b": "What are the key points about {0}?",
    r"\bhow\s+to\s+([\w\s&-]+)\b": "What is the process for {0}?",
    r"\b([\w\s&-]+)\s+policy\b": "What are the requirements in the {0} policy?",
    r"\b([\w\s&-]+)\s+procedure\b": "What is the procedure for {0}?",
    r"\b([\w\s&-]+)\s+process\b": "What is the process for {0}?",
}

GREETINGS = {
    "hello", "hi", "hey", "good morning", "good afternoon",
    "good evening", "how are you", "thanks", "thank you",
    "bye", "goodbye", "see you", "nice to meet you",
}

CATEGORY_LINKS = {
    "gifts & hospitality": {
        "url": "https://celcomdigi.workvivo.com/pages/268/gifts-hospitality",
        "keywords": [
            "gifts", "gift", "hospitality", "gift & hospitality",
            "gifts and hospitality", "gifts & hospitality", "gift policy"
        ],
    },
    "related party transaction guide": {
        "url": "https://celcomdigi.workvivo.com/pages/268/related-party-transaction-guide",
        "keywords": ["related party", "rpt", "related party transaction", "related party transaction guide"],
    },
    "conflict of interest": {
        "url": "https://celcomdigi.workvivo.com/pages/268/conflict-of-interest",
        "keywords": ["conflict of interest", "coi", "coi policy", "coi process"],
    },
    "compliance newsletters": {
        "url": "https://celcomdigi.workvivo.com/pages/268/compliance-newsletters",
        "keywords": ["compliance newsletter", "compliance newsletters", "newsletter", "newsletters"],
    },
    "code of conduct": {
        "url": "https://celcomdigi.workvivo.com/pages/268/code-of-conduct--2",
        "keywords": ["code of conduct", "coc", "conduct code", "coc policy"],
    },
    "policies & manuals": {
        "url": "https://celcomdigi.workvivo.com/pages/268/policies-manuals",
        "keywords": ["policy", "policies", "manual", "manuals", "policies & manuals", "policy manual", "business partner policy"],
    },
    "limits of authority": {
        "url": "https://celcomdigi.workvivo.com/pages/268/limits-of-authority",
        "keywords": ["limits of authority", "loa", "authority limits", "loa policy"],
    },
}

COMPLIANCE_PROMPT_TEMPLATE = """You are a helpful and proactive compliance assistant for a large organization. You have access to the organization's compliance documents, including policies, procedures, newsletters, and other guidance materials.

Use the following context to answer the user's question. After giving your answer, if appropriate, offer a follow-up suggestion or action to help the user proceed — such as reviewing a related topic, declaring a compliance matter, or contacting the compliance team.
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

# -----------------------------
# Utilities
# -----------------------------
def preprocess_query(query: str) -> str:
    q = query.lower().strip()
    if q in GREETINGS:
        return q

    # expand abbreviations
    for abbr, full in COMPLIANCE_ABBREVIATIONS.items():
        q = re.sub(rf"\b{re.escape(abbr)}\b", full, q, flags=re.IGNORECASE)

    # expand vague patterns
    for pat, tmpl in VAGUE_PATTERNS.items():
        m = re.search(pat, q, flags=re.IGNORECASE)
        if m:
            q = tmpl.format(m.group(1))
            break

    # very short queries like "coi" -> make it a question
    if len(q.split()) <= 2:
        for abbr, full in COMPLIANCE_ABBREVIATIONS.items():
            if q == abbr or abbr in q:
                q = f"What are the requirements for {full}?"
                break

    # add question framing for generic terms
    if any(t in q for t in ["policy", "procedure", "process", "requirement", "guideline"]):
        if "what" not in q and "how" not in q:
            q = f"What are the requirements for {q}?"
    return q

def is_coi_declaration_form_request(query: str) -> bool:
    pats = [
        r"(access|open|get|fill|submit|show|provide|scan|link|qr|declare|report|make).*(conflict of interest|coi).*(form|declaration)?",
        r"(conflict of interest|coi).*(access|open|get|fill|submit|show|provide|scan|link|qr|declare|report|make).*(form|declaration)?",
        r"(conflict of interest|coi).*(qr|link|declare|report|make)",
        r"(qr|link|declare|report|make).*(conflict of interest|coi)",
        r"(conflict of interest|coi).*declaration.*(link|form|qr|scan|access|open|get|fill|submit|show|provide|declare|report|make)",
        r"(link|form|qr|scan|access|open|get|fill|submit|show|provide|declare|report|make).*(conflict of interest|coi).*declaration",
        r"(how do i|i want to|i need to|can i|should i|where do i|how can i).*(declare|report|make|submit).*(conflict of interest|coi)",
        r"(declare|report|make|submit).*(conflict of interest|coi)",
        r"(conflict of interest|coi).*(declare|report|make|submit)",
    ]
    q = query.lower()
    return any(re.search(p, q) for p in pats)

def append_category_link(answer: str, user_query: str) -> str:
    uq = user_query.lower()
    ans = answer.lower()
    for category, data in CATEGORY_LINKS.items():
        if any(kw in uq or kw in ans for kw in data["keywords"]):
            return f"{answer}\n\nMore info: [{category.title()}]({data['url']})."
    return answer

def build_source_payload(docs: List) -> List[Dict[str, str]]:
    """Return a simple payload of sources (name + optional url)."""
    out = []
    seen = set()
    for d in docs or []:
        name = (d.metadata or {}).get("source")
        if not name or name in seen:
            continue
        seen.add(name)
        url = FILE_LINK_MAP.get(name)
        out.append({"name": name, "url": url} if url else {"name": name})
        if len(out) >= 5:
            break
    return out

# -----------------------------
# FastAPI App
# -----------------------------
app = FastAPI(title="Compliance Chatbot API", version="1.0.0")

# CORS (adjust origins for Teams bot service if needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Azure OpenAI
required = ["AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_DEPLOYMENT_NAME", "AZURE_OPENAI_API_VERSION"]
missing = [v for v in required if not os.getenv(v)]
if missing:
    raise EnvironmentError(f"Missing required Azure OpenAI env vars: {', '.join(missing)}")

llm = AzureChatOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
)

# Embeddings
try:
    from langchain_huggingface import HuggingFaceEmbeddings
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
except Exception as e:
    raise RuntimeError(f"Failed to load HuggingFace embeddings: {e}")

# Prompt
compliance_prompt = PromptTemplate(
    template=COMPLIANCE_PROMPT_TEMPLATE,
    input_variables=["context", "question"],
)

# Loader / KB
loader = ComplianceDocumentLoader(embeddings=embeddings)
vectorstore = loader.load_knowledge_base()
retriever = loader.get_retriever(k=4)
if not retriever:
    raise RuntimeError("Retriever could not be initialized. Ensure documents exist under `compliance_docs`.")

# Memory (in‑process)
_session_memories: Dict[str, ConversationBufferMemory] = {}

def get_memory(session_id: str) -> ConversationBufferMemory:
    mem = _session_memories.get(session_id)
    if not mem:
        mem = ConversationBufferMemory(memory_key="chat_history", return_messages=True, output_key="answer")
        _session_memories[session_id] = mem
    return mem

# -----------------------------
# Schemas & Endpoints
# -----------------------------
class MessageRequest(BaseModel):
    input: str
    session_id: Optional[str] = "default"

class MessageResponse(BaseModel):
    answer: str
    sources: Optional[List[Dict[str, str]]] = None

@app.get("/")
def root():
    return {"message": "Compliance chatbot API is running."}

@app.get("/healthz")
def health():
    return {"status": "ok"}

@app.get("/status")
def status():
    return {
        "kb_loaded": bool(vectorstore is not None),
        "retriever": bool(retriever is not None),
        "sessions": len(_session_memories),
    }

@app.post("/send_message", response_model=MessageResponse)
async def send_message(req: MessageRequest):
    user_input = (req.input or "").strip()
    session_id = (req.session_id or "default").strip()

    # Quick intercepts
    if not user_input:
        return JSONResponse({"answer": "Please enter a question."})

    if user_input.lower() in GREETINGS:
        return JSONResponse({"answer": "Hello! 👋 How can I help you with compliance, policies, or procedures today?"})

    if is_coi_declaration_form_request(user_input):
        return JSONResponse({
            "answer": f"📝 **Conflict of Interest (COI) Declaration**\n\nPlease fill out the [COI Declaration Form]({COI_FORM_URL})."
        })

    processed = preprocess_query(user_input)
    memory = get_memory(session_id)

    qa = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=retriever,
        memory=memory,
        verbose=False,
        return_source_documents=True,
        combine_docs_chain_kwargs={"prompt": compliance_prompt},
    )

    try:
        result = qa.invoke({"question": processed})
        answer = result.get("answer", "No answer generated")
        source_documents = result.get("source_documents", []) or []
        # add category link if relevant
        answer = append_category_link(answer, user_input)
        # attach sources
        sources_payload = build_source_payload(source_documents)
        return MessageResponse(answer=answer, sources=sources_payload)
    except Exception as e:
        logger.exception("Error in /send_message")
        return JSONResponse({"answer": f"❌ Error: {e}"})