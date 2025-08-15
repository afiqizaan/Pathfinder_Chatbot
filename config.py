"""
Configuration file for the Compliance FAQ Chatbot
"""

import os
from typing import List

# Chatbot Configuration
CHATBOT_NAME = "Compliance FAQ Chatbot"
CHATBOT_DESCRIPTION = "Intelligent compliance assistant for policy and procedure questions"

# Document Processing
DOCS_DIRECTORY = "compliance_docs"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 100
MAX_RECURSION_LIMIT = 3000

# Retrieval Configuration
RETRIEVER_K = 4  # Number of documents to retrieve
SIMILARITY_THRESHOLD = 0.7  # Minimum similarity score

# Response Configuration
MAX_RESPONSE_LENGTH = 2000
SHOW_SOURCES_MIN_LENGTH = 200
SHOW_SOURCES_KEYWORDS = [
    'policy', 'procedure', 'compliance', 'regulation', 'requirement',
    'guideline', 'standard', 'rule', 'protocol', 'process',
    'data protection', 'privacy', 'security', 'audit', 'risk',
    'due diligence', 'integrity', 'ethics', 'code of conduct',
    'complaint', 'safety', 'training', 'manual', 'guide'
]

# Greeting Keywords (for hiding sources)
GREETING_KEYWORDS = [
    'hello', 'hi', 'hey', 'good morning', 'good afternoon', 
    'good evening', 'how are you', 'thanks', 'thank you',
    'bye', 'goodbye', 'see you', 'nice to meet you'
]

# Supported File Types
SUPPORTED_EXTENSIONS = {
    '.pdf': 'PDF Documents',
    '.docx': 'Word Documents', 
    '.doc': 'Word Documents',
    '.pptx': 'PowerPoint Presentations',
    '.ppt': 'PowerPoint Presentations',
    '.md': 'Markdown Files'
}

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = '%(asctime)s %(levelname)s %(message)s'

# Cache Configuration
CACHE_FILE = "document_cache.json"
KNOWLEDGE_BASE_DIR = "compliance_knowledge_base"

# Performance Configuration
ENABLE_INCREMENTAL_LOADING = True
ENABLE_CACHING = True
ENABLE_FALLBACK_LOADING = True

# UI Configuration
WELCOME_MESSAGE_MAX_DOCS = 5  # Max docs to show in welcome message
ENABLE_COMMANDS = True
ENABLE_STATUS_COMMANDS = True

# Commands Configuration
AVAILABLE_COMMANDS = {
    'help': 'Show help message',
    'list': 'List all available documents', 
    'clear': 'Clear conversation history',
    'status': 'Show system status'
}

# Error Messages
ERROR_MESSAGES = {
    'no_knowledge_base': "❌ Knowledge base not available. Please ensure compliance documents are loaded.",
    'loading_failed': "❌ Failed to load document: {filename}",
    'processing_error': "❌ Error processing your question: {error}",
    'no_documents': "⚠️ No compliance documents found. Please add documents to the compliance_docs directory."
}

# Success Messages
SUCCESS_MESSAGES = {
    'conversation_cleared': "🔄 Conversation history cleared! You can start fresh now.",
    'all_systems_operational': "All systems operational! 🎯"
} 