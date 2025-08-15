import os
import openai
import pandas as pd
from langchain.schema import Document
from langchain.document_loaders.csv_loader import CSVLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain_openai.embeddings import AzureOpenAIEmbeddings
from dotenv import load_dotenv
import fitz  # PyMuPDF

load_dotenv()

# Load embeddings
embeddings = AzureOpenAIEmbeddings(
    azure_deployment="OpenAISophiaADA",
    openai_api_version="2023-05-15",
)

def create_vector_database(file_path, pdf_paths, output_path):
    all_documents = []

    # Load the CSV document
    loader = CSVLoader(file_path=file_path, encoding="utf-8", csv_args={'delimiter': ','})
    docs = loader.load()
    print("CSV data loaded successfully.")

    # Split CSV documents into chunks
    csv_documents = RecursiveCharacterTextSplitter(
        chunk_size=1000, separators=["\n", "\n\n"], chunk_overlap=200
    ).split_documents(docs)
    all_documents.extend(csv_documents)

    # Load and process each PDF
    for pdf_path in pdf_paths:
        print(f"Processing PDF: {pdf_path}")  # Debugging line
        if not os.path.exists(pdf_path):
            print(f"File not found: {pdf_path}")
            continue
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()

        # Split the text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, separators=["\n", "\n\n"], chunk_overlap=200
        )
        text_chunks = text_splitter.split_text(text)

        # Convert chunks to Document objects
        pdf_documents = [Document(page_content=chunk) for chunk in text_chunks]
        all_documents.extend(pdf_documents)

    # Create FAISS database
    db = FAISS.from_documents(documents=all_documents, embedding=embeddings)
    db.save_local(output_path)
    print(f"Database saved at {output_path}")

if __name__ == "__main__":
    # Specify file paths for each user role
    general_file_path = os.path.join(os.path.dirname(__file__), "Chatbot FAQs v060924.csv")
    procurement_file_path = os.path.join(os.path.dirname(__file__), "Chatbot FAQs v060924PIT.csv")
    
    # List of PDF files to embed
    pdf_paths = [
        os.path.join(os.path.dirname(__file__), "CD Coupa User Guide v202401.pdf"),
        os.path.join(os.path.dirname(__file__), "CD Coupa Change Requests v20230731.pdf"),
        os.path.join(os.path.dirname(__file__), "CD Coupa User Guide _ Sourcing PR.pdf"),
        os.path.join(os.path.dirname(__file__), "CD Procurement Manual & LoA v202307.pdf"),
        os.path.join(os.path.dirname(__file__), "New Supplier Registration Form v20240801.pdf"),
        os.path.join(os.path.dirname(__file__), "Finance IC Process and Procurement Updates.pdf"),
        os.path.join(os.path.dirname(__file__), "Enterprise Business - Buy To Sell Process.pdf"),
        os.path.join(os.path.dirname(__file__), "Coupa Guidelines for Supplier v20240801.pdf"),
        os.path.join(os.path.dirname(__file__), "D Coupa User Guide v202305.pdf"),
        os.path.join(os.path.dirname(__file__), "Sourcing Event Launch (S2 & S3) Approval v202308.pdf"),
        os.path.join(os.path.dirname(__file__), "Service Request (SR) for User Access Related Request.pdf"),
        os.path.join(os.path.dirname(__file__), "PIC_Procurement.pdf"),
        os.path.join(os.path.dirname(__file__), "Policies & Manuals _ Workplace.pdf"),
        os.path.join(os.path.dirname(__file__), "Procurement Support _ Workplace.pdf"),
        os.path.join(os.path.dirname(__file__), "Supplier Onboarding & Registration _ Workplace.pdf"),
        os.path.join(os.path.dirname(__file__), "Investment Approval _ Workplace.pdf"),
    ]

    # Create combined vector databases for both user roles
    create_vector_database(general_file_path, pdf_paths, "./faiss-db-general")