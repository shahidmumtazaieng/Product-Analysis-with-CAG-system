# Enhanced E-commerce Analytics Backend

## Overview

This enhanced backend system provides a complete integration layer between your React/Next.js frontend and the AI-powered e-commerce analytics system. It includes support for:

- **Product Analysis Tools**: Best sellers, gap analysis, price analysis with multi-platform support
- **TikTok Shop Learning Chatbot**: Multimodal AI chatbot with RAG integration
- **API Key Management**: Complete CRUD operations with validation and demo mode
- **User Management**: Firebase integration with YouTube verification
- **Demo vs BYOK**: Flexible business model supporting both demo mode and user-provided API keys

## New Enhanced Modules

### 1. Enhanced Product Analysis API (`enhanced_product_analysis_api.py`)

**Features:**
- Frontend-compatible tool and platform selection
- Multi-country support with validation
- Demo mode and user API key switching
- Structured JSON responses matching frontend expectations
- Tool-specific insights and recommendations

**Key Methods:**
```python
await product_analysis_api.get_available_tools()
await product_analysis_api.get_platform_countries()
await product_analysis_api.execute_analysis(user_id, tool, platform, country, ...)
```

### 2. Enhanced TikTok Chatbot API (`enhanced_tiktok_chatbot_api.py`)

**Features:**
- Multimodal chat (text, image, combined)
- Session management with conversation history
- Company Gemini API key usage (always uses company keys)
- Context-aware responses with RAG integration
- Follow-up suggestions and source citations

**Key Methods:**
```python
await tiktok_chatbot_api.initialize_chat_session(user_id, session_id)
await tiktok_chatbot_api.process_chat_message(user_id, session_id, message, images)
await tiktok_chatbot_api.get_chat_history(user_id, session_id)
```

### 3. Enhanced API Key Management (`enhanced_api_key_management.py`)

**Features:**
- Complete CRUD operations for API keys
- Provider validation (Anthropic, Bright Data, OpenAI, Gemini)
- Key format validation and testing
- Quota management and usage tracking
- Demo mode configuration

**Key Methods:**
```python
await enhanced_api_key_mgmt.add_api_key(user_id, provider, api_key, ...)
await enhanced_api_key_mgmt.update_api_key(user_id, provider, ...)
await enhanced_api_key_mgmt.validate_api_keys(user_id)
await enhanced_api_key_mgmt.get_demo_mode_config(user_id)
```

### 4. Main Backend Integration (`main_enhanced_backend.py`)

**Features:**
- Complete FastAPI application with all endpoints
- CORS configuration for frontend integration
- Authentication handling with Firebase tokens
- Error handling and logging
- Health checks and monitoring

## API Endpoints

### Product Analysis Endpoints

```
GET /api/analysis/tools - Get available analysis tools
GET /api/analysis/platforms - Get platform-country matrix
POST /api/analysis/validate - Validate analysis request
POST /api/analysis/execute - Execute product analysis
```

### TikTok Chatbot Endpoints

```
POST /api/chat/tiktok/initialize - Initialize chat session
POST /api/chat/tiktok/message - Send message to chatbot
GET /api/chat/tiktok/history/{session_id} - Get chat history
DELETE /api/chat/tiktok/clear/{session_id} - Clear chat session
GET /api/chat/tiktok/sessions - Get user sessions
```

### API Key Management Endpoints

```
GET /api/user/api-keys - Get user's API keys
POST /api/user/api-keys - Add API key
PUT /api/user/api-keys/{provider} - Update API key
DELETE /api/user/api-keys/{provider} - Delete API key
POST /api/user/api-keys/validate - Validate all keys
GET /api/user/demo-mode - Get demo mode config
```

### User Management Endpoints

```
GET /api/user/profile - Get user profile
POST /api/auth/verify-youtube - Verify YouTube subscription
```

## Frontend Integration Guide

### 1. Product Analysis Flow

```typescript
// Get available tools
const tools = await fetch('/api/analysis/tools').then(r => r.json());

// Get platforms for selected tool
const platforms = await fetch('/api/analysis/platforms').then(r => r.json());

// Execute analysis
const analysis = await fetch('/api/analysis/execute', {
  method: 'POST',
  body: new FormData({
    firebase_token: userToken,
    tool: 'best_sellers',
    platform: 'amazon',
    country: 'United States',
    use_company_keys: true,
    is_demo: false
  })
});
```

### 2. TikTok Chatbot Integration

```typescript
// Initialize chat session
const session = await fetch('/api/chat/tiktok/initialize', {
  method: 'POST',
  body: new FormData({
    firebase_token: userToken
  })
});

// Send message (text + images)
const response = await fetch('/api/chat/tiktok/message', {
  method: 'POST',
  body: JSON.stringify({
    message: "How do I optimize my TikTok Shop?",
    session_id: session.session_id,
    images: [base64Image], // Optional
    message_type: "multimodal"
  }),
  headers: { 'Content-Type': 'application/json' }
});
```

### 3. API Key Management

```typescript
// Get user API keys
const apiKeys = await fetch(`/api/user/api-keys?firebase_token=${userToken}`)
  .then(r => r.json());

// Add new API key
const result = await fetch('/api/user/api-keys', {
  method: 'POST',
  body: new FormData({
    firebase_token: userToken,
    provider: 'anthropic',
    api_key: 'sk-ant-...',
    nickname: 'My Anthropic Key',
    quota_limit: 100.0
  })
});
```

## Environment Variables

```bash
# Required environment variables
COMPANY_GEMINI_API_KEY=your_company_gemini_key
COMPANY_ANTHROPIC_API_KEY=your_company_anthropic_key
COMPANY_BRIGHT_DATA_API_KEY=your_company_bright_data_key

# Database connections
NEON_CONNECTION_STRING=postgresql://...
NEO4J_URI=neo4j://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# Firebase configuration
FIREBASE_PROJECT_ID=your_project_id
FIREBASE_PRIVATE_KEY=your_private_key
```

## Response Formats

### Analysis Result
```json
{
  "success": true,
  "result": {
    "analysisType": "best_sellers",
    "insights": [
      "Analyzed 50 best-selling products on Amazon in United States",
      "Products sorted by sales performance and profitability potential"
    ],
    "recommendations": [
      "Focus on products with high sales volume and low competition",
      "Consider 3x markup potential for profitability"
    ],
    "metrics": {
      "totalAnalyzed": 50,
      "bestSellersFound": 23,
      "avgSalesScore": 85.3
    },
    "csvData": [
      {
        "title": "Product Name",
        "price": 29.99,
        "rating": 4.5,
        "reviews": 1250,
        "sales_score": 95
      }
    ]
  }
}
```

### Chat Response
```json
{
  "success": true,
  "response": {
    "message": "To optimize your TikTok Shop...",
    "sources": [
      {
        "title": "TikTok Shop Best Practices",
        "content": "Key strategies include...",
        "relevance_score": 0.9
      }
    ],
    "suggestions": [
      "How do I improve my product photos?",
      "What are effective hashtag strategies?"
    ],
    "confidence": 0.85
  }
}
```

## Installation & Setup

1. **Install Dependencies**
```bash
pip install fastapi uvicorn pydantic anthropic google-generativeai
pip install firebase-admin psycopg2-binary neo4j
```

2. **Set Environment Variables**
```bash
export COMPANY_GEMINI_API_KEY="your_key_here"
export NEON_CONNECTION_STRING="postgresql://..."
```

3. **Run the Server**
```bash
python main_enhanced_backend.py
```

4. **Access Documentation**
- API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## Business Logic

### Demo Mode vs BYOK (Bring Your Own Keys)

**Demo Mode:**
- Users can try analysis tools with daily/monthly limits
- Uses company API keys
- Limited to basic tools (best_sellers, gap_analysis, price_analysis)
- No user API keys required

**BYOK Mode:**
- Users provide their own API keys (Anthropic, Bright Data, etc.)
- Full access to all tools and features
- No usage limits (subject to user's API quotas)
- Enhanced privacy and control

**TikTok Learning Chatbot:**
- Always uses company Gemini API keys
- Available to all users regardless of mode
- Supports multimodal interactions (text + images)
- Integrated with RAG system for contextual responses

## Error Handling

All endpoints return consistent error formats:

```json
{
  "success": false,
  "error": "error_code",
  "message": "Human-readable error message",
  "details": {} // Optional additional details
}
```

Common error codes:
- `validation_failed`: Request parameters invalid
- `api_keys_required`: User needs to configure API keys
- `quota_exceeded`: Demo mode limits reached
- `authentication_failed`: Invalid Firebase token
- `service_unavailable`: Backend service temporarily down

## Testing

Use the health check endpoint to verify all services:

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "services": {
    "product_analysis": "ready",
    "tiktok_chatbot": "ready",
    "api_key_management": "ready",
    "user_management": "ready"
  }
}
```

## Security Considerations

- All API keys are encrypted before storage
- Firebase tokens are validated for authentication
- CORS is configured for specific frontend domains
- Rate limiting can be added for production deployment
- User data isolation is maintained across all operations

## Next Steps

1. **Deploy to Production**: Use Docker containers and cloud services
2. **Add Monitoring**: Implement logging, metrics, and alerting
3. **Scale Database**: Configure connection pooling and read replicas
4. **Add Caching**: Implement Redis for session storage and caching
5. **Enhanced Security**: Add rate limiting, input validation, and audit logging
