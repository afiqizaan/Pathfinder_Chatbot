# Compliance FAQ Chatbot - Deployment Guide

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Azure OpenAI account
- Compliance documents (PDF, Word, PowerPoint)

### 1. Installation
```bash
# Clone or download the project
cd RAG-Document-Chatbot

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your Azure OpenAI credentials
```

### 2. Add Your Documents
```bash
# Place your compliance documents in the compliance_docs directory
mkdir compliance_docs
# Copy your PDF, Word, and PowerPoint files here
```

### 3. Run the Application
```bash
chainlit run app.py
```

## 🔧 Configuration

### Environment Variables (.env)
```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=your_endpoint_here
AZURE_OPENAI_DEPLOYMENT_NAME=your_llm_deployment
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=your_embedding_deployment
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

### Customization (config.py)
- **CHUNK_SIZE**: Text chunk size for processing (default: 1000)
- **RETRIEVER_K**: Number of documents to retrieve (default: 4)
- **SHOW_SOURCES_KEYWORDS**: Keywords that trigger source display
- **GREETING_KEYWORDS**: Keywords that hide source display

## 📁 File Structure
```
RAG-Document-Chatbot/
├── app.py                 # Main application
├── document_loader.py     # Document processing
├── config.py             # Configuration settings
├── compliance_docs/      # Your compliance documents
├── requirements.txt      # Python dependencies
├── chainlit.md          # UI configuration
└── README.md            # Documentation
```

## 🎯 Usage

### Available Commands
- `help` - Show help message
- `list` - List all available documents
- `clear` - Clear conversation history
- `status` - Show system status

### Example Questions
- "What are the data protection requirements?"
- "How should I handle customer complaints?"
- "What is the conflict of interest process?"
- "Tell me about integrity due diligence"

## 🔍 Troubleshooting

### Common Issues

**1. Recursion Errors**
- The system automatically handles recursion errors
- Uses fallback loading methods
- Check logs for specific file issues

**2. Document Loading Failures**
- Ensure files are not password-protected
- Check file permissions
- Try opening files manually to verify they're readable

**3. Azure OpenAI Errors**
- Verify API credentials in .env file
- Check deployment names and API version
- Ensure sufficient API quota

**4. Memory Issues**
- Reduce CHUNK_SIZE in config.py
- Limit number of concurrent sessions
- Monitor system resources

### Performance Optimization

**1. For Large Document Collections**
```python
# In config.py
CHUNK_SIZE = 500  # Smaller chunks
RETRIEVER_K = 2   # Fewer retrieved documents
```

**2. For Better Response Quality**
```python
# In config.py
RETRIEVER_K = 6   # More retrieved documents
SIMILARITY_THRESHOLD = 0.8  # Higher similarity threshold
```

## 🔒 Security Considerations

### Best Practices
1. **API Key Security**
   - Never commit .env files to version control
   - Use environment variables in production
   - Rotate API keys regularly

2. **Document Security**
   - Ensure sensitive documents are properly secured
   - Implement access controls if needed
   - Consider document encryption for highly sensitive content

3. **Network Security**
   - Use HTTPS in production
   - Implement proper firewall rules
   - Consider VPN access for remote users

## 🚀 Production Deployment

### Option 1: Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["chainlit", "run", "app.py", "--host", "0.0.0.0", "--port", "8000"]
```

### Option 2: Cloud Deployment
- **Azure**: Use Azure App Service or Container Instances
- **AWS**: Use ECS or Lambda with API Gateway
- **GCP**: Use Cloud Run or App Engine

### Option 3: Local Network Deployment
```bash
# Run on local network
chainlit run app.py --host 0.0.0.0 --port 8000
```

## 📊 Monitoring

### Logs
- Application logs are written to console
- Use `--log-level DEBUG` for detailed logging
- Consider log aggregation for production

### Health Checks
- Use the `status` command to check system health
- Monitor document loading success rates
- Track API usage and costs

## 🔄 Maintenance

### Regular Tasks
1. **Update Documents**: Add new compliance documents to `compliance_docs/`
2. **Restart Application**: Restart to load new documents
3. **Monitor Performance**: Check response times and accuracy
4. **Update Dependencies**: Keep Python packages updated

### Backup Strategy
- Backup the `compliance_docs/` directory
- Backup the knowledge base cache
- Backup configuration files

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review application logs
3. Test with the diagnostic tools provided
4. Contact the development team

---

*Last Updated: January 2024* 