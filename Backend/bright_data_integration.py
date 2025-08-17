import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.chat_models import init_chat_model
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage
from api_key_management import APIKeyManager
from product_analysis_tools import ProductAnalysisTools

logger = logging.getLogger(__name__)

class BrightDataMCPIntegration:
    """Enhanced Bright Data MCP server integration with secure API key handling"""
    
    def __init__(self, api_key_manager: APIKeyManager):
        self.api_key_manager = api_key_manager
        self.product_tools = ProductAnalysisTools()
        self.active_clients = {}  # Cache for MCP clients
        self.rate_limits = {}     # Track API rate limits per user
        
    async def _get_mcp_client(self, api_key: str, user_id: str) -> MultiServerMCPClient:
        """Get or create MCP client for Bright Data with secure API key handling"""
        client_key = f"bright_data_{user_id}"
        
        # Check if we have a cached client for this user
        if client_key in self.active_clients:
            return self.active_clients[client_key]
        
        try:
            # Create new MCP client with Bright Data configuration
            client = MultiServerMCPClient({
                "bright_data": {
                    "command": "npx",
                    "args": ["@brightdata/mcp"],
                    "env": {
                        "API_TOKEN": api_key,
                        "WEB_UNLOCKER_ZONE": os.getenv("WEB_UNLOCKER_ZONE", "unblocker"),
                        "BROWSER_ZONE": os.getenv("BROWSER_ZONE", "scraping_browser"),
                        "DATACENTER_ZONE": os.getenv("DATACENTER_ZONE", "datacenter"),
                        "RESIDENTIAL_ZONE": os.getenv("RESIDENTIAL_ZONE", "residential"),
                        "MOBILE_ZONE": os.getenv("MOBILE_ZONE", "mobile")
                    },
                    "transport": "stdio",
                }
            })
            
            # Initialize the client
            await client.ainit()
            
            # Cache the client
            self.active_clients[client_key] = client
            
            logger.info(f"Bright Data MCP client initialized for user {user_id}")
            return client
            
        except Exception as e:
            logger.error(f"Failed to initialize Bright Data MCP client for user {user_id}: {str(e)}")
            raise Exception(f"MCP client initialization failed: {str(e)}")
    
    async def _get_llm_agent(self, api_keys: Dict[str, str], user_id: str):
        """Get LLM agent with appropriate API key"""
        try:
            # Determine which LLM to use based on available API keys
            if "openai" in api_keys and api_keys["openai"]:
                llm = init_chat_model("gpt-4", api_key=api_keys["openai"])
                logger.info(f"Using OpenAI GPT-4 for user {user_id}")
            elif "gemini" in api_keys and api_keys["gemini"]:
                llm = init_chat_model("gemini-1.5-pro", api_key=api_keys["gemini"])
                logger.info(f"Using Gemini 1.5 Pro for user {user_id}")
            else:
                raise Exception("No valid LLM API key found")
            
            # Get MCP client
            bright_data_key = api_keys.get("bright_data", "")
            if not bright_data_key:
                raise Exception("Bright Data API key not found")
            
            mcp_client = await self._get_mcp_client(bright_data_key, user_id)
            
            # Create agent with MCP tools
            agent = create_react_agent(
                llm,
                tools=mcp_client.get_tools(),
                state_modifier="You are a professional e-commerce product research analyst."
            )
            
            return agent, mcp_client
            
        except Exception as e:
            logger.error(f"Failed to create LLM agent for user {user_id}: {str(e)}")
            raise Exception(f"Agent creation failed: {str(e)}")
    
    async def check_rate_limits(self, user_id: str, is_demo: bool = False) -> Dict[str, Any]:
        """Check API rate limits for user"""
        current_time = datetime.now()
        user_limits = self.rate_limits.get(user_id, {
            "requests_today": 0,
            "last_reset": current_time.date(),
            "demo_requests": 0,
            "demo_tokens": 0
        })
        
        # Reset daily limits if it's a new day
        if user_limits["last_reset"] != current_time.date():
            user_limits["requests_today"] = 0
            user_limits["last_reset"] = current_time.date()
        
        if is_demo:
            # Check demo limits
            demo_info = await self.api_key_manager.check_demo_session(user_id)
            if not demo_info.get("can_use", False):
                return {
                    "allowed": False,
                    "reason": "Demo limits exceeded",
                    "demo_info": demo_info
                }
        else:
            # Check regular limits (adjust based on user plan)
            daily_limit = 1000  # Default daily limit
            if user_limits["requests_today"] >= daily_limit:
                return {
                    "allowed": False,
                    "reason": "Daily rate limit exceeded",
                    "reset_time": "midnight UTC"
                }
        
        return {"allowed": True}
    
    async def update_usage_tracking(self, user_id: str, tokens_used: int = 0, is_demo: bool = False):
        """Update usage tracking for user"""
        current_time = datetime.now()
        
        if user_id not in self.rate_limits:
            self.rate_limits[user_id] = {
                "requests_today": 0,
                "last_reset": current_time.date(),
                "demo_requests": 0,
                "demo_tokens": 0
            }
        
        self.rate_limits[user_id]["requests_today"] += 1
        
        if is_demo:
            await self.api_key_manager.update_demo_usage(user_id, tokens_used)
            self.rate_limits[user_id]["demo_requests"] += 1
            self.rate_limits[user_id]["demo_tokens"] += tokens_used
    
    async def execute_product_analysis(
        self,
        user_id: str,
        tool: str,
        platform: str,
        country: str,
        params: Dict[str, Any],
        use_company_keys: bool = False,
        is_demo: bool = False
    ) -> Dict[str, Any]:
        """Execute product analysis with Bright Data MCP integration"""
        
        try:
            # Check rate limits
            rate_check = await self.check_rate_limits(user_id, is_demo)
            if not rate_check["allowed"]:
                return {
                    "success": False,
                    "error": "Rate limit exceeded",
                    "details": rate_check
                }
            
            # Get effective API keys
            api_keys = await self.api_key_manager.get_effective_api_keys(user_id, use_company_keys)
            
            if not api_keys.get("bright_data"):
                return {
                    "success": False,
                    "error": "Bright Data API key not configured"
                }
            
            # Create analysis configuration
            analysis_config = self.product_tools.create_analysis_config(tool, platform, country, params)
            
            if "error" in analysis_config:
                return {
                    "success": False,
                    "error": analysis_config["error"]
                }
            
            # Get LLM agent
            agent, mcp_client = await self._get_llm_agent(api_keys, user_id)
            
            # Execute analysis
            logger.info(f"Starting {tool} analysis for {platform}/{country} - User: {user_id}")
            
            result = await self._run_analysis_agent(
                agent=agent,
                prompt=analysis_config["prompt"],
                mcp_tools=analysis_config["mcp_tools"],
                user_id=user_id
            )
            
            # Parse and validate result
            analysis_result = await self._process_analysis_result(result, analysis_config)
            
            # Update usage tracking
            tokens_used = self._estimate_tokens_used(result)
            await self.update_usage_tracking(user_id, tokens_used, is_demo)
            
            return {
                "success": True,
                "analysis": analysis_result,
                "metadata": {
                    "tool": tool,
                    "platform": platform,
                    "country": country,
                    "execution_time": datetime.now().isoformat(),
                    "tokens_used": tokens_used,
                    "is_demo": is_demo
                }
            }
            
        except Exception as e:
            logger.error(f"Analysis execution failed for user {user_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "metadata": {
                    "tool": tool,
                    "platform": platform,
                    "country": country,
                    "execution_time": datetime.now().isoformat()
                }
            }
    
    async def _run_analysis_agent(
        self,
        agent,
        prompt: str,
        mcp_tools: List[str],
        user_id: str
    ) -> Dict[str, Any]:
        """Run the analysis agent with the specified prompt and tools"""
        
        try:
            # Create the analysis message
            messages = [HumanMessage(content=prompt)]
            
            # Execute the agent
            logger.info(f"Running analysis agent for user {user_id}")
            config = {"configurable": {"thread_id": f"analysis_{user_id}_{datetime.now().timestamp()}"}}
            
            result = await agent.ainvoke({"messages": messages}, config=config)
            
            # Extract the final message
            if "messages" in result and result["messages"]:
                final_message = result["messages"][-1]
                if hasattr(final_message, 'content'):
                    return {
                        "content": final_message.content,
                        "message_count": len(result["messages"]),
                        "status": "completed"
                    }
            
            return {
                "content": str(result),
                "status": "completed"
            }
            
        except Exception as e:
            logger.error(f"Agent execution failed: {str(e)}")
            return {
                "content": f"Analysis failed: {str(e)}",
                "status": "failed",
                "error": str(e)
            }
    
    async def _process_analysis_result(self, raw_result: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Process and validate analysis result"""
        
        try:
            content = raw_result.get("content", "")
            
            # Try to extract JSON from the content
            json_result = self._extract_json_from_content(content)
            
            if json_result:
                # Validate against expected output format
                expected_format = config.get("expected_output", {})
                validation_result = self._validate_output_format(json_result, expected_format)
                
                return {
                    "data": json_result,
                    "raw_content": content,
                    "validation": validation_result,
                    "format": "json"
                }
            else:
                # Return as text if JSON extraction fails
                return {
                    "data": {"analysis": content},
                    "raw_content": content,
                    "format": "text"
                }
                
        except Exception as e:
            logger.error(f"Result processing failed: {str(e)}")
            return {
                "data": {"error": "Processing failed", "raw_content": str(raw_result)},
                "raw_content": str(raw_result),
                "format": "error"
            }
    
    def _extract_json_from_content(self, content: str) -> Optional[Dict[str, Any]]:
        """Extract JSON data from content string"""
        try:
            # Look for JSON blocks in the content
            import re
            
            # Try to find JSON between ```json and ```
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            # Try to find JSON between { and }
            json_match = re.search(r'(\{.*\})', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            # Try to parse the entire content as JSON
            return json.loads(content)
            
        except (json.JSONDecodeError, AttributeError) as e:
            logger.debug(f"JSON extraction failed: {str(e)}")
            return None
    
    def _validate_output_format(self, data: Dict[str, Any], expected_format: Dict[str, Any]) -> Dict[str, Any]:
        """Validate output against expected format"""
        validation = {
            "valid": True,
            "missing_fields": [],
            "unexpected_fields": [],
            "field_coverage": 0
        }
        
        try:
            if not expected_format:
                return validation
            
            total_expected = len(expected_format)
            found_fields = 0
            
            for field_name, expected_subfields in expected_format.items():
                if field_name in data:
                    found_fields += 1
                    # Could add deeper validation of subfields here
                else:
                    validation["missing_fields"].append(field_name)
            
            # Check for unexpected fields
            for field_name in data:
                if field_name not in expected_format:
                    validation["unexpected_fields"].append(field_name)
            
            validation["field_coverage"] = found_fields / total_expected if total_expected > 0 else 1
            validation["valid"] = validation["field_coverage"] > 0.5  # At least 50% fields present
            
        except Exception as e:
            logger.error(f"Validation failed: {str(e)}")
            validation["valid"] = False
            validation["error"] = str(e)
        
        return validation
    
    def _estimate_tokens_used(self, result: Dict[str, Any]) -> int:
        """Estimate tokens used in the analysis"""
        try:
            content = result.get("content", "")
            # Rough estimation: 4 characters per token
            estimated_tokens = len(str(content)) // 4
            return max(estimated_tokens, 100)  # Minimum 100 tokens
        except:
            return 500  # Default estimation
    
    async def cleanup_client(self, user_id: str):
        """Clean up MCP client for user"""
        client_key = f"bright_data_{user_id}"
        if client_key in self.active_clients:
            try:
                client = self.active_clients[client_key]
                await client.cleanup()
                del self.active_clients[client_key]
                logger.info(f"Cleaned up MCP client for user {user_id}")
            except Exception as e:
                logger.error(f"Client cleanup failed for user {user_id}: {str(e)}")
    
    async def get_available_tools_for_platform(self, platform: str) -> List[str]:
        """Get available MCP tools for a specific platform"""
        return self.product_tools.get_platform_specific_tools(platform)
    
    async def health_check(self) -> Dict[str, Any]:
        """Check the health status of the Bright Data integration"""
        try:
            # Test with a minimal configuration
            test_api_key = os.getenv("COMPANY_BRIGHT_DATA_API_KEY", "")
            if not test_api_key:
                return {
                    "status": "unhealthy",
                    "error": "No test API key available"
                }
            
            # Try to create a test client
            test_client = await self._get_mcp_client(test_api_key, "health_check")
            tools = test_client.get_tools()
            
            return {
                "status": "healthy",
                "available_tools": len(tools),
                "mcp_server": "connected",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
