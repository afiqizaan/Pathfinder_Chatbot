import os
import sys
import io
import hashlib
import json
import logging
from pathlib import Path
from typing import List, Dict
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    PyPDFLoader,
    UnstructuredWordDocumentLoader,
    UnstructuredPowerPointLoader,
)
import fitz

logger = logging.getLogger(__name__)

class ComplianceDocumentLoader:
    def __init__(self, docs_directory: str = "compliance_docs", embeddings=None):
        self.docs_directory = Path(docs_directory)
        self.embeddings = embeddings
        self.vectorstore = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=3500,
            chunk_overlap=500,
            separators=["\n\n", "\n", "•", " - ", "|"]
        )
        self.cache_file = "document_cache.json"
        self._init_ocr_engines()

    def _init_ocr_engines(self):
        self.ocr_engines = {}
        logger.info("🧠 OCR engines will be loaded lazily on demand.")

    def _get_paddleocr(self):
        if 'paddleocr' not in self.ocr_engines:
            try:
                from paddleocr import PaddleOCR
                self.ocr_engines['paddleocr'] = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
                logger.info("✅ PaddleOCR initialized on demand")
            except Exception as e:
                logger.warning(f"❌ Failed to initialize PaddleOCR: {e}")
        return self.ocr_engines.get('paddleocr')

    def _extract_text_from_image(self, image_data: bytes) -> str:
        """Extract text from image using available OCR engines."""
        try:
            from PIL import Image
            import numpy as np
            image = Image.open(io.BytesIO(image_data)).convert("RGB")
            image_array = np.array(image)
            ocr = self._get_paddleocr()
            if ocr:
                result = ocr.ocr(image_array)
                if isinstance(result, list) and len(result) > 0:
                    if isinstance(result[0], dict) and "rec_texts" in result[0]:
                        return "\n".join(result[0]["rec_texts"])
                    elif isinstance(result[0], list):
                        return "\n".join(line[1][0] for line in result[0] if line and len(line) >= 2)
                logger.warning("⚠️ Unrecognized OCR result format")
                return ""
            else:
                logger.warning("❌ No OCR engine initialized")
                return ""
        except Exception as e:
            logger.error(f"Error extracting text from image: {e}")
            return ""

    def _extract_images_from_powerpoint(self, file_path: Path) -> List[bytes]:
        """Extract images from PowerPoint file."""
        images = []
        try:
            from pptx import Presentation
            from pptx.enum.shapes import MSO_SHAPE_TYPE
            prs = Presentation(str(file_path))
            for slide_num, slide in enumerate(prs.slides):
                for shape in slide.shapes:
                    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                        picture = shape
                        try:
                            img_data = picture.image.blob
                            images.append(img_data)
                        except Exception as e:
                            logger.warning(f"Error extracting image from slide {slide_num}: {e}")
                            continue
            logger.info(f"Extracted {len(images)} images from PowerPoint: {file_path.name}")
        except ImportError:
            logger.warning("python-pptx not available for PowerPoint image extraction")
        except Exception as e:
            logger.error(f"Error extracting images from PowerPoint {file_path.name}: {e}")
        return images

    def _is_scanned_pdf(self, file_path: Path) -> bool:
        """Determine if a PDF is scanned (image-only) by checking if any text exists."""
        try:
            doc = fitz.open(str(file_path))
            for page in doc:
                if page.get_text().strip():
                    return False  # Contains selectable text
            return True
        except Exception as e:
            logger.warning(f"Could not determine if scanned PDF: {e}")
            return False

    def _get_file_hash(self, file_path: Path) -> str:
        """Generate a hash for a file to detect changes."""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            logger.error(f"Error generating hash for {file_path}: {e}")
            return ""

    def _load_cache(self) -> Dict[str, str]:
        """Load the document cache from disk."""
        try:
            if Path(self.cache_file).exists():
                with open(self.cache_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading cache: {e}")
        return {}

    def _save_cache(self, cache: Dict[str, str]):
        """Save the document cache to disk."""
        try:
            with open(self.cache_file, 'w') as f:
                json.dump(cache, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving cache: {e}")

    def _get_changed_files(self) -> List[Path]:
        """Get list of files that have changed since last run."""
        if not self.docs_directory.exists():
            return []
        current_cache = self._load_cache()
        changed_files = []
        for file_path in self.docs_directory.rglob("*"):
            if file_path.is_file():
                file_hash = self._get_file_hash(file_path)
                file_key = str(file_path.relative_to(self.docs_directory))
                if file_key not in current_cache or current_cache[file_key] != file_hash:
                    changed_files.append(file_path)
                    current_cache[file_key] = file_hash
        # Remove files that no longer exist
        existing_files = {str(f.relative_to(self.docs_directory)) for f in self.docs_directory.rglob("*") if f.is_file()}
        removed_files = [k for k in current_cache.keys() if k not in existing_files]
        for removed_file in removed_files:
            del current_cache[removed_file]
            logger.info(f"Removed from cache: {removed_file}")
        self._save_cache(current_cache)
        return changed_files

    def enrich_doc_metadata(self, doc: Document, file_path: Path):
        rel_path = str(file_path.relative_to(self.docs_directory))
        topic = file_path.parent.name
        doc.metadata["source"] = rel_path
        doc.metadata["topic"] = topic
        doc.metadata["file_type"] = file_path.suffix.lower()
        doc.page_content = f"{topic}\n{file_path.stem}\n\n{doc.page_content}"

    def _load_pdf_safely(self, file_path: Path) -> List[Document]:
        """Load PDF using PyPDFLoader, fallback to alternative on error."""
        from langchain_community.document_loaders import PyPDFLoader
        try:
            loader = PyPDFLoader(str(file_path))
            docs = loader.load()
            logger.info(f"Loaded PDF: {file_path.name} ({len(docs)} pages)")
            return docs
        except Exception as e:
            logger.warning(f"PDF loading error in {file_path.name}: {e}")
            # You can add more sophisticated fallbacks if needed
            return []

    def _load_powerpoint_safely(self, file_path: Path) -> List[Document]:
        """Load PowerPoint using UnstructuredPowerPointLoader."""
        from langchain_community.document_loaders import UnstructuredPowerPointLoader
        try:
            loader = UnstructuredPowerPointLoader(str(file_path))
            docs = loader.load()
            logger.info(f"Loaded PowerPoint: {file_path.name} ({len(docs)} slides)")
            return docs
        except Exception as e:
            logger.warning(f"PowerPoint loading error in {file_path.name}: {e}")
            return []

    def load_documents(self) -> List[Document]:
        """Load all documents from the compliance_docs directory with proper metadata and chunking."""
        documents = []
        if not self.docs_directory.exists():
            logger.warning(f"Directory {self.docs_directory} does not exist. Creating it.")
            self.docs_directory.mkdir(exist_ok=True)
            return documents

        for file_path in self.docs_directory.rglob("*"):
            if file_path.is_file():
                try:
                    ext = file_path.suffix.lower()
                    docs = []
                    if ext == ".pdf":
                        docs = self._load_pdf_safely(file_path)
                    elif ext in [".docx", ".doc"]:
                        loader = UnstructuredWordDocumentLoader(str(file_path))
                        docs = loader.load()
                    elif ext in [".ppt", ".pptx"]:
                        docs = self._load_powerpoint_safely(file_path)
                    elif ext == ".md":
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        docs = [Document(page_content=content, metadata={})]
                    elif ext in [".png", ".jpg", ".jpeg"]:
                        with open(file_path, "rb") as f:
                            image_data = f.read()
                        text = self._extract_text_from_image(image_data)
                        docs = [Document(page_content=text, metadata={})] if text.strip() else []
                    else:
                        logger.warning(f"Unsupported file type: {ext} for {file_path.name}")
                        continue

                    for doc in docs:
                        self.enrich_doc_metadata(doc, file_path)
                        documents.append(doc)
                except Exception as e:
                    logger.error(f"Error loading {file_path.name}: {e}")
                    continue

        logger.info(f"Total documents loaded: {len(documents)}")
        return documents

    # Add your vectorstore and knowledge base functions below as before.
    # Example:
    def create_knowledge_base(self, file_path: str = "compliance_knowledge_base"):
        documents = self.load_documents()
        if not documents:
            logger.warning("No documents found. Please add compliance documents to the compliance_docs directory.")
            return None

        chunks = self.text_splitter.split_documents(documents)
        logger.info(f"Created {len(chunks)} text chunks")

        if self.embeddings:
            from langchain_community.vectorstores import FAISS
            self.vectorstore = FAISS.from_documents(chunks, self.embeddings)  # <-- FIX
            logger.info("Knowledge base created successfully")
            self.save_knowledge_base(file_path)
            return self.vectorstore
        else:
            logger.error("No embeddings provided")
            return None


    def save_knowledge_base(self, file_path: str = "compliance_knowledge_base"):
        if self.vectorstore:
            self.vectorstore.save_local(file_path)
            logger.info(f"Knowledge base saved to {file_path}")
        else:
            logger.error("No knowledge base to save")

    def load_knowledge_base(self, file_path: str = "compliance_knowledge_base"):
        from langchain_community.vectorstores import FAISS
        try:
            if Path(file_path).exists() and self.embeddings:
                changed_files = self._get_changed_files()
                if not changed_files:
                    logger.info("No documents have changed. Loading existing knowledge base.")
                    self.vectorstore = FAISS.load_local(file_path, self.embeddings, allow_dangerous_deserialization=True)
                    logger.info(f"Knowledge base loaded from {file_path}")
                    return self.vectorstore
                else:
                    logger.info(f"Found {len(changed_files)} changed documents. Updating knowledge base...")
                    return self.update_knowledge_base(changed_files, file_path)
            else:
                logger.info("No existing knowledge base found. Creating new one...")
                return self.create_knowledge_base()
        except Exception as e:
            logger.error(f"Error loading knowledge base: {e}")
            return self.create_knowledge_base()

    def update_knowledge_base(self, changed_files: List[Path], file_path: str = "compliance_knowledge_base"):
        # Minimal update logic (optional: you can leave as is or enhance as in your original code)
        logger.info(f"Updating knowledge base with {len(changed_files)} changed documents...")
        # For simplicity, just recreate from scratch:
        return self.create_knowledge_base(file_path)

    def get_retriever(self, k: int = 4):
        if not self.vectorstore:
            self.load_knowledge_base()
        if self.vectorstore:
            return self.vectorstore.as_retriever(search_kwargs={"k": k})
        else:
            return None

    def list_loaded_documents(self) -> List[str]:
        if not self.vectorstore:
            return []
        sources = set()
        try:
            docstore_dict = getattr(self.vectorstore.docstore, '_dict', {})
            for doc in docstore_dict.values():
                if hasattr(doc, 'metadata') and 'source' in doc.metadata:
                    sources.add(doc.metadata['source'])
        except Exception as e:
            logger.warning(f"Could not access document sources: {e}")
        return list(sources)

__all__ = ["ComplianceDocumentLoader"]
