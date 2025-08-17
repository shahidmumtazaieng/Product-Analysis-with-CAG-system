import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain.memory import ConversationBufferWindowMemory
from api_key_management import APIKeyManager
import pandas as pd

logger = logging.getLogger(__name__)

@dataclass
class ConversationContext:
    """Context for conversation including analysis data and metadata"""
    products: List[Dict[str, Any]]
    summary: Dict[str, Any]
    insights: List[Dict[str, Any]]
    platform: str
    tool: str
    total_products: int
    country: str = "unknown"
    timestamp: str = ""

class ConversationalRAGSystem:
    """RAG system for conversational analysis of scraped product data"""
    
    def __init__(self, api_key_manager: APIKeyManager):
        self.api_key_manager = api_key_manager
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        self.conversation_memories = {}  # Store conversation history per user
        
    async def _get_embeddings(self, api_keys: Dict[str, str]):
        """Get embeddings model with available API keys"""
        if "openai" in api_keys and api_keys["openai"]:
            return OpenAIEmbeddings(openai_api_key=api_keys["openai"])
        else:
            # Fallback to a free/local embedding solution if needed
            raise Exception("No embedding model API key available")
    
    async def _get_llm(self, api_keys: Dict[str, str]):
        """Get LLM with available API keys"""
        if "openai" in api_keys and api_keys["openai"]:
            return init_chat_model("gpt-4o-mini", api_key=api_keys["openai"])
        elif "gemini" in api_keys and api_keys["gemini"]:
            return init_chat_model("gemini-1.5-flash", api_key=api_keys["gemini"])
        else:
            raise Exception("No LLM API key available")
    
    def _prepare_context_documents(self, context: ConversationContext) -> List[str]:
        """Prepare context documents for RAG"""
        documents = []
        
        # Summary document
        if context.summary:
            summary_text = f"Analysis Summary for {context.platform} {context.tool}:\n"
            for key, value in context.summary.items():
                summary_text += f"- {key.replace('_', ' ').title()}: {value}\n"
            documents.append(summary_text)
        
        # Insights document
        if context.insights:
            insights_text = f"Key Insights from {context.platform} analysis:\n"
            for insight in context.insights:
                insights_text += f"- {insight.get('title', 'Insight')}: {insight.get('description', '')}\n"
                if insight.get('action'):
                    insights_text += f"  Action: {insight['action']}\n"
            documents.append(insights_text)
        
        # Product data chunks
        if context.products:
            # Group products by category for better context
            products_by_category = {}
            for product in context.products:
                category = product.get('category', 'unknown')
                if category not in products_by_category:
                    products_by_category[category] = []
                products_by_category[category].append(product)
            
            for category, products in products_by_category.items():
                category_text = f"Products in {category} category:\n"
                for product in products[:10]:  # Limit to avoid too much context
                    product_text = f"Product: {product.get('name', 'Unknown')}\n"
                    product_text += f"Price: {product.get('price', 'N/A')}\n"
                    product_text += f"Rating: {product.get('rating', 'N/A')}\n"
                    product_text += f"Reviews: {product.get('reviews', 'N/A')}\n"
                    product_text += f"Competition: {product.get('competition', 'N/A')}\n"
                    product_text += f"Opportunity Score: {product.get('opportunity', 'N/A')}\n"
                    if product.get('profit_margin'):
                        product_text += f"Profit Margin: {product['profit_margin']}\n"
                    product_text += "---\n"
                    category_text += product_text
                
                documents.append(category_text)
        
        return documents
    
    async def _create_vector_store(self, documents: List[str], api_keys: Dict[str, str]):
        """Create vector store from documents"""
        try:
            embeddings = await self._get_embeddings(api_keys)
            
            # Split documents into chunks
            all_chunks = []
            for doc in documents:
                chunks = self.text_splitter.split_text(doc)
                all_chunks.extend(chunks)
            
            if not all_chunks:
                raise Exception("No document chunks created")
            
            # Create vector store
            vector_store = FAISS.from_texts(all_chunks, embeddings)
            return vector_store
            
        except Exception as e:
            logger.error(f"Failed to create vector store: {str(e)}")
            raise Exception(f"Vector store creation failed: {str(e)}")
    
    def _get_conversation_memory(self, user_id: str, max_messages: int = 10):
        """Get or create conversation memory for user"""
        if user_id not in self.conversation_memories:
            self.conversation_memories[user_id] = ConversationBufferWindowMemory(
                k=max_messages,
                return_messages=True
            )
        return self.conversation_memories[user_id]
    
    def _generate_system_prompt(self, context: ConversationContext) -> str:
        """Generate system prompt with context"""
        return f"""You are an expert e-commerce product analysis assistant. You have access to detailed product analysis data from {context.platform} for {context.total_products} products using {context.tool} analysis.

Your role is to:
1. Answer questions about the product data with specific details and numbers
2. Provide actionable business insights and recommendations
3. Identify trends, patterns, and opportunities in the data
4. Compare products, categories, and market segments
5. Suggest strategies for product selection, pricing, and market entry

Context:
- Platform: {context.platform}
- Analysis Type: {context.tool}
- Total Products Analyzed: {context.total_products}
- Country: {context.country}
- Analysis Date: {context.timestamp}

Guidelines:
- Always base your answers on the actual data provided
- Include specific numbers, product names, and metrics when relevant
- If asked about products not in the data, clearly state the limitations
- Provide actionable recommendations when appropriate
- Be concise but comprehensive in your responses
- When showing lists or data, format them clearly

You have access to product details including names, prices, ratings, reviews, competition levels, profit margins, and opportunity scores. Use this information to provide detailed, data-driven responses."""

    async def process_conversation(
        self,
        user_id: str,
        message: str,
        context: ConversationContext,
        conversation_history: List[Dict[str, Any]],
        use_company_keys: bool = False,
        is_demo: bool = False
    ) -> Dict[str, Any]:
        """Process conversational query with RAG"""
        
        try:
            # Check demo limits if applicable
            if is_demo:
                demo_info = await self.api_key_manager.check_demo_session(user_id)
                if not demo_info.get("can_use", False):
                    return {
                        "success": False,
                        "error": "Demo session limits exceeded",
                        "demo_usage": demo_info
                    }
            
            # Get API keys
            api_keys = await self.api_key_manager.get_effective_api_keys(user_id, use_company_keys)
            
            # Prepare documents and create vector store
            documents = self._prepare_context_documents(context)
            vector_store = await self._create_vector_store(documents, api_keys)
            
            # Search for relevant context
            relevant_docs = vector_store.similarity_search(message, k=5)
            relevant_context = "\n\n".join([doc.page_content for doc in relevant_docs])
            
            # Get LLM and conversation memory
            llm = await self._get_llm(api_keys)
            memory = self._get_conversation_memory(user_id)
            
            # Prepare messages
            system_prompt = self._generate_system_prompt(context)
            
            # Build conversation context with history
            messages = [SystemMessage(content=system_prompt)]
            
            # Add relevant context from vector search
            if relevant_context:
                context_message = f"Relevant data context for the current question:\n{relevant_context}"
                messages.append(SystemMessage(content=context_message))
            
            # Add recent conversation history
            for hist_msg in conversation_history[-5:]:  # Last 5 messages for context
                if hist_msg['role'] == 'user':
                    messages.append(HumanMessage(content=hist_msg['content']))
                # Note: We don't add AI messages to avoid confusion
            
            # Add current user message
            messages.append(HumanMessage(content=message))
            
            # Get response from LLM
            logger.info(f"Processing conversation for user {user_id}: {message[:100]}...")
            response = await llm.ainvoke(messages)
            
            # Estimate tokens used (rough estimation)
            total_text = system_prompt + relevant_context + message + response.content
            estimated_tokens = len(total_text) // 4  # Rough estimate
            
            # Update demo usage if applicable
            demo_usage = None
            if is_demo:
                usage_result = await self.api_key_manager.update_demo_usage(user_id, estimated_tokens)
                demo_usage = usage_result
            
            # Update conversation memory
            memory.save_context(
                {"input": message},
                {"output": response.content}
            )
            
            # Identify data references (simplified)
            data_references = []
            if "product" in message.lower():
                data_references.append("product_data")
            if "category" in message.lower() or "categories" in message.lower():
                data_references.append("category_analysis")
            if "price" in message.lower() or "pricing" in message.lower():
                data_references.append("pricing_data")
            if "competition" in message.lower() or "competitor" in message.lower():
                data_references.append("competition_analysis")
            
            return {
                "success": True,
                "response": response.content,
                "tokens_used": estimated_tokens,
                "data_references": data_references,
                "demo_usage": demo_usage,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Conversation processing failed for user {user_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_suggested_questions(self, context: ConversationContext) -> List[str]:
        """Generate suggested questions based on context"""
        questions = []
        
        if context.platform.lower() == "amazon":
            questions.extend([
                "What are the most profitable products in the analysis?",
                "Which products have the lowest competition?",
                "Show me products with high ratings but low review counts",
                "What's the average price range for each category?",
                "Which sellers appear most frequently in the results?"
            ])
        
        elif context.platform.lower() == "tiktok_shop":
            questions.extend([
                "What are the trending products on TikTok Shop?",
                "Which products have viral potential?",
                "Show me products with high engagement rates",
                "What categories perform best on TikTok?",
                "Which products have the best price-to-engagement ratio?"
            ])
        
        # General questions for any platform
        questions.extend([
            f"What insights can you provide about {context.platform} market trends?",
            "Compare the top 3 categories by opportunity score",
            "What products should I avoid based on high competition?",
            "Give me a summary of the key findings",
            "What's the market entry strategy you'd recommend?"
        ])
        
        return questions[:8]  # Return top 8 suggestions
    
    def clear_conversation_history(self, user_id: str):
        """Clear conversation history for a user"""
        if user_id in self.conversation_memories:
            del self.conversation_memories[user_id]
    
    async def export_conversation_summary(
        self,
        user_id: str,
        context: ConversationContext,
        conversation_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a conversation summary for export"""
        
        try:
            memory = self._get_conversation_memory(user_id)
            
            summary = {
                "session_info": {
                    "platform": context.platform,
                    "tool": context.tool,
                    "total_products": context.total_products,
                    "country": context.country,
                    "analysis_date": context.timestamp,
                    "conversation_date": datetime.now().isoformat()
                },
                "conversation_stats": {
                    "total_messages": len(conversation_history),
                    "user_messages": len([m for m in conversation_history if m['role'] == 'user']),
                    "assistant_messages": len([m for m in conversation_history if m['role'] == 'assistant'])
                },
                "key_topics_discussed": [],  # Could be enhanced with NLP
                "conversation_history": conversation_history
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Failed to export conversation summary: {str(e)}")
            return {"error": str(e)}
