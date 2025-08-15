# Compliance FAQ Chatbot 🤖

An intelligent chatbot that answers compliance-related questions based on your organization's policies and procedures. Built with Chainlit, LangChain, and Azure OpenAI.

## Features

- **📚 Pre-loaded Knowledge Base**: Automatically loads compliance documents from a designated directory
- **🔍 Smart Document Search**: Uses advanced embeddings to find relevant information
- **💬 Conversational Interface**: Natural language Q&A with context memory
- **📄 Source Citations**: Shows which documents your answers come from
- **🔄 Session Memory**: Maintains conversation context throughout the session
- **📁 Multi-format Support**: Handles PDF, Word, PowerPoint, and Markdown files

## Quick Start

### 1. Prerequisites

- Python 3.8+
- Azure OpenAI account and API credentials
- Compliance documents in various formats

### 2. Installation

```bash
# Clone the repository
git clone <repository-url>
cd RAG-Document-Chatbot

# Install dependencies
   pip install -r requirements.txt
   ```

### 3. Environment Setup

Create a `.env` file in the project root:

```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_azure_openai_api_key
AZURE_OPENAI_ENDPOINT=your_azure_openai_endpoint
AZURE_OPENAI_DEPLOYMENT_NAME=your_llm_deployment_name
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=your_embedding_deployment_name
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

### 4. Add Compliance Documents

Place your compliance documents in the `compliance_docs` directory:

```
compliance_docs/
├── data_protection_policy.md
├── customer_complaint_handling.md
├── safety_protocols.md
├── audit_procedures.pdf
├── regulatory_guidelines.docx
└── training_materials.pptx
```

### 5. Run the Application

```bash
# Start the chatbot
chainlit run app.py
```

The application will:
1. Load all documents from the `compliance_docs` directory
2. Create embeddings and build a knowledge base
3. Start the web interface at `http://localhost:8000`

## Usage

### Starting a Conversation

1. Open your browser and navigate to the application URL
2. The chatbot will show you the loaded documents
3. Start asking compliance-related questions

### Example Questions

- "What are the data protection requirements for customer information?"
- "How should I handle a customer complaint?"
- "What are the safety protocols for working with chemicals?"
- "Tell me about the escalation procedures for complaints"
- "What are my rights regarding personal data access?"
- "How long should we retain customer records?"

### Adding New Documents

To add new compliance documents:

1. Place the files in the `compliance_docs` directory
2. Restart the application
3. The chatbot will automatically include them in its knowledge base

## Architecture

### Components

- **Frontend**: Chainlit web interface
- **LLM**: Azure OpenAI for text generation
- **Embeddings**: HuggingFace sentence-transformers for document search
- **Vector Store**: FAISS for efficient similarity search
- **Framework**: LangChain for orchestration

### Document Processing

1. **Loading**: Documents are loaded based on file type
2. **Chunking**: Text is split into manageable chunks
3. **Embedding**: Chunks are converted to vector embeddings
4. **Indexing**: Embeddings are stored in FAISS for fast retrieval
5. **Querying**: User questions are matched against document chunks

### Knowledge Base Management

- **Automatic Loading**: Documents are loaded on startup
- **Persistent Storage**: Knowledge base is saved to disk
- **Incremental Updates**: New documents are added on restart
- **Source Tracking**: All answers include source document citations

## Configuration

### Document Loader Settings

Edit `document_loader.py` to customize:

- Document directory path
- Chunk size and overlap
- Supported file types
- Embedding model selection

### Chatbot Settings

Edit `app.py` to modify:

- Number of retrieved documents (k parameter)
- Memory settings
- Response formatting
- Error handling

## Troubleshooting

### Common Issues

1. **No documents loaded**
   - Check that files are in the `compliance_docs` directory
   - Verify file formats are supported
   - Check console logs for loading errors

2. **Embedding errors**
   - Ensure internet connection for model download
   - Check HuggingFace model availability
   - Verify embedding model name

3. **Azure OpenAI errors**
   - Verify API credentials in `.env` file
   - Check deployment names and API version
   - Ensure sufficient API quota

4. **Memory issues**
   - Reduce chunk size in document loader
   - Limit number of concurrent sessions
   - Monitor system resources

### Logging

The application provides detailed logging:

```bash
# View logs in console
chainlit run app.py --log-level DEBUG
```

## Development

### Project Structure

```
RAG-Document-Chatbot/
├── app.py                 # Main application
├── document_loader.py     # Document processing
├── compliance_docs/       # Compliance documents
├── requirements.txt       # Dependencies
├── chainlit.md           # UI configuration
└── README.md             # This file
```

### Adding New Features

1. **Custom Document Types**: Extend `ComplianceDocumentLoader`
2. **New Embedding Models**: Modify embedding configuration
3. **Additional LLM Providers**: Update LLM initialization
4. **Enhanced UI**: Customize Chainlit interface

## Security Considerations

- Store API keys securely in environment variables
- Implement access controls for sensitive documents
- Regular security updates for dependencies
- Monitor API usage and costs
- Secure document storage and transmission

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For questions and support:

- Check the troubleshooting section
- Review the documentation
- Open an issue on GitHub
- Contact the development team

---

*Built with ❤️ for better compliance management* 