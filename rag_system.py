"""
RAG (Retrieval Augmented Generation) System for Automated Email Responses
"""
from typing import List, Dict, Optional, Tuple
import os
from datetime import datetime
import uuid

# LangChain imports
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.prompts import ChatPromptTemplate
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain.schema import Document

from config import get_settings

settings = get_settings()


class RAGSystem:
    """
    RAG System for generating automated email responses using LLM
    """
    
    def __init__(self):
        """Initialize RAG system with embeddings and vector store"""
        self.settings = get_settings()
        
        # Initialize embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=self.settings.OPENAI_API_KEY,
            model=self.settings.EMBEDDING_MODEL
        )
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            openai_api_key=self.settings.OPENAI_API_KEY,
            model_name=self.settings.OPENAI_MODEL,
            temperature=0.3,  # Lower temperature for more consistent responses
            max_tokens=500
        )
        
        # Initialize vector store
        self.vector_store = None
        self._initialize_vector_store()
        
        # Prompt template for email responses
        self.response_template = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful customer support assistant. 
            Generate a professional, concise email response based on the context provided.
            Be empathetic, clear, and actionable. If you cannot fully answer, 
            acknowledge the issue and indicate that a human agent will follow up.
            
            Context from knowledge base:
            {context}
            """),
            ("human", """Customer Email Subject: {subject}
            
            Customer Email Body:
            {body}
            
            Generate an appropriate response:""")
        ])
    
    def _initialize_vector_store(self):
        """Initialize or load existing vector store"""
        try:
            # Try to load existing vector store
            if os.path.exists(self.settings.CHROMA_PERSIST_DIR):
                self.vector_store = Chroma(
                    persist_directory=self.settings.CHROMA_PERSIST_DIR,
                    embedding_function=self.embeddings
                )
                print(f"Loaded existing vector store from {self.settings.CHROMA_PERSIST_DIR}")
            else:
                # Create new vector store with sample knowledge base
                self.vector_store = Chroma(
                    persist_directory=self.settings.CHROMA_PERSIST_DIR,
                    embedding_function=self.embeddings
                )
                self._seed_knowledge_base()
                print(f"Created new vector store at {self.settings.CHROMA_PERSIST_DIR}")
        except Exception as e:
            print(f"Error initializing vector store: {e}")
            self.vector_store = None
    
    def _seed_knowledge_base(self):
        """Seed vector store with initial knowledge base"""
        sample_kb = [
            {
                "question": "How do I reset my password?",
                "answer": "To reset your password: 1) Go to the login page, 2) Click 'Forgot Password', 3) Enter your email address, 4) Check your email for reset link, 5) Follow the link and create a new password.",
                "category": "technical"
            },
            {
                "question": "What payment methods do you accept?",
                "answer": "We accept all major credit cards (Visa, MasterCard, American Express), PayPal, and bank transfers. For enterprise customers, we also offer invoice-based billing.",
                "category": "billing"
            },
            {
                "question": "How do I cancel my subscription?",
                "answer": "To cancel your subscription: 1) Log into your account, 2) Go to Account Settings, 3) Click on 'Subscription', 4) Select 'Cancel Subscription', 5) Confirm cancellation. You'll have access until the end of your billing period.",
                "category": "billing"
            },
            {
                "question": "How long does shipping take?",
                "answer": "Standard shipping takes 5-7 business days. Express shipping (2-3 business days) and overnight shipping options are available at checkout for an additional fee.",
                "category": "general"
            },
            {
                "question": "What is your refund policy?",
                "answer": "We offer a 30-day money-back guarantee. If you're not satisfied, contact us within 30 days of purchase for a full refund. The product must be in original condition.",
                "category": "billing"
            },
            {
                "question": "How do I contact support?",
                "answer": "You can reach our support team via: 1) Email: support@company.com, 2) Live chat on our website (9 AM - 5 PM EST), 3) Phone: 1-800-SUPPORT. Average response time is under 2 hours.",
                "category": "general"
            },
            {
                "question": "My account is locked. What should I do?",
                "answer": "Accounts are typically locked after multiple failed login attempts for security. Wait 15 minutes and try again, or click 'Forgot Password' to reset. If still locked, contact support immediately.",
                "category": "technical"
            },
            {
                "question": "How do I upgrade my plan?",
                "answer": "To upgrade: 1) Log into your account, 2) Go to 'Billing & Plans', 3) Choose your desired plan, 4) Confirm upgrade. You'll be charged the prorated difference immediately.",
                "category": "billing"
            },
            {
                "question": "Do you offer enterprise pricing?",
                "answer": "Yes! For teams of 10+ users, we offer custom enterprise pricing with volume discounts, dedicated support, and additional features. Contact sales@company.com for a quote.",
                "category": "billing"
            },
            {
                "question": "How do I export my data?",
                "answer": "To export your data: 1) Go to Settings > Data Management, 2) Click 'Export Data', 3) Select format (CSV, JSON, or Excel), 4) Click 'Download'. Export may take a few minutes for large datasets.",
                "category": "technical"
            }
        ]
        
        documents = []
        for item in sample_kb:
            content = f"Question: {item['question']}\nAnswer: {item['answer']}\nCategory: {item['category']}"
            doc = Document(
                page_content=content,
                metadata={
                    "question": item["question"],
                    "category": item["category"],
                    "kb_id": str(uuid.uuid4())
                }
            )
            documents.append(doc)
        
        if documents and self.vector_store:
            self.vector_store.add_documents(documents)
            self.vector_store.persist()
            print(f"Seeded knowledge base with {len(documents)} entries")
    
    def add_to_knowledge_base(
        self, 
        question: str, 
        answer: str, 
        category: str,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Add new entry to knowledge base
        
        Args:
            question: Question text
            answer: Answer text
            category: Category
            metadata: Optional additional metadata
            
        Returns:
            KB entry ID
        """
        kb_id = str(uuid.uuid4())
        content = f"Question: {question}\nAnswer: {answer}\nCategory: {category}"
        
        meta = {
            "question": question,
            "category": category,
            "kb_id": kb_id,
            "added_at": datetime.utcnow().isoformat()
        }
        if metadata:
            meta.update(metadata)
        
        doc = Document(page_content=content, metadata=meta)
        
        if self.vector_store:
            self.vector_store.add_documents([doc])
            self.vector_store.persist()
        
        return kb_id
    
    def retrieve_relevant_context(
        self, 
        query: str, 
        k: int = 3,
        category_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve relevant context from knowledge base
        
        Args:
            query: User query
            k: Number of results to retrieve
            category_filter: Optional category to filter by
            
        Returns:
            List of relevant documents with metadata
        """
        if not self.vector_store:
            return []
        
        try:
            # Build filter if category provided
            filter_dict = None
            if category_filter:
                filter_dict = {"category": category_filter}
            
            # Retrieve similar documents
            results = self.vector_store.similarity_search_with_score(
                query, 
                k=k,
                filter=filter_dict
            )
            
            relevant_docs = []
            for doc, score in results:
                relevant_docs.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "relevance_score": float(1 - score)  # Convert distance to similarity
                })
            
            return relevant_docs
        except Exception as e:
            print(f"Error retrieving context: {e}")
            return []
    
    def generate_response(
        self,
        subject: str,
        body: str,
        category: Optional[str] = None
    ) -> Tuple[str, float, List[str]]:
        """
        Generate automated email response using RAG
        
        Args:
            subject: Email subject
            body: Email body
            category: Optional email category for filtering
            
        Returns:
            Tuple of (response_text, confidence_score, kb_source_ids)
        """
        try:
            # Retrieve relevant context
            query = f"{subject} {body}"
            relevant_docs = self.retrieve_relevant_context(
                query, 
                k=3,
                category_filter=category
            )
            
            if not relevant_docs:
                return self._generate_fallback_response(subject, body)
            
            # Build context from relevant documents
            context = "\n\n".join([doc["content"] for doc in relevant_docs])
            kb_sources = [doc["metadata"].get("kb_id", "") for doc in relevant_docs]
            
            # Calculate confidence based on relevance scores
            avg_relevance = sum(doc["relevance_score"] for doc in relevant_docs) / len(relevant_docs)
            confidence = min(avg_relevance * 1.2, 0.95)  # Boost slightly but cap at 0.95
            
            # Generate response using LLM
            prompt = self.response_template.format_messages(
                context=context,
                subject=subject,
                body=body
            )
            
            response = self.llm.invoke(prompt)
            response_text = response.content.strip()
            
            # Add signature
            response_text += "\n\nBest regards,\nCustomer Support Team"
            
            return response_text, confidence, kb_sources
            
        except Exception as e:
            print(f"Error generating response: {e}")
            return self._generate_fallback_response(subject, body)
    
    def _generate_fallback_response(
        self, 
        subject: str, 
        body: str
    ) -> Tuple[str, float, List[str]]:
        """
        Generate fallback response when RAG fails
        
        Args:
            subject: Email subject
            body: Email body
            
        Returns:
            Tuple of (response_text, confidence_score, kb_source_ids)
        """
        response = f"""Thank you for contacting us regarding: {subject}

We have received your message and are reviewing your inquiry. A member of our support team will get back to you within 24 hours with a detailed response.

If this is urgent, please call our support line at 1-800-SUPPORT.

Best regards,
Customer Support Team"""
        
        return response, 0.5, []
    
    def evaluate_response_quality(self, response: str, email_body: str) -> float:
        """
        Evaluate quality of generated response
        
        Args:
            response: Generated response
            email_body: Original email body
            
        Returns:
            Quality score (0-1)
        """
        # Simple quality metrics
        score = 0.5
        
        # Check response length (not too short, not too long)
        if 100 < len(response) < 1000:
            score += 0.2
        
        # Check for key elements
        if "thank you" in response.lower() or "thanks" in response.lower():
            score += 0.1
        
        if "best regards" in response.lower() or "sincerely" in response.lower():
            score += 0.1
        
        # Check if response is relevant (contains some words from query)
        email_words = set(email_body.lower().split())
        response_words = set(response.lower().split())
        overlap = len(email_words & response_words)
        if overlap > 3:
            score += 0.1
        
        return min(score, 1.0)


# Singleton instance
_rag_system = None


def get_rag_system() -> RAGSystem:
    """Get or create RAG system singleton"""
    global _rag_system
    if _rag_system is None:
        _rag_system = RAGSystem()
    return _rag_system
