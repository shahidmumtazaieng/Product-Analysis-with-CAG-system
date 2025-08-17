"""
YouTube Subscription Verification System
AI-powered screenshot analysis to verify user subscriptions
"""

import os
import logging
import base64
from typing import Dict, Any, Tuple, Optional
from datetime import datetime
from enum import Enum
from PIL import Image
import io
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class AuthorizationResult(str, Enum):
    """YouTube verification results"""
    APPROVED = "approved"
    REJECTED = "rejected"
    INVALID_IMAGE = "invalid_image"
    CHANNEL_NOT_FOUND = "channel_not_found"
    NOT_SUBSCRIBED = "not_subscribed"
    UNCLEAR_IMAGE = "unclear_image"

class YouTubeVerificationAI:
    """AI-powered YouTube subscription verification"""

    def __init__(self):
        """Initialize the verification system"""
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY required for YouTube verification")

        # Configure Gemini
        genai.configure(api_key=self.gemini_api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

        # Your YouTube channel configuration
        self.channel_config = {
            "channel_name": "Bilal Sirbuland",
            "channel_handle": "@BilalSirbuland",
            "channel_url": "https://www.youtube.com/@BilalSirbuland",
            "expected_subscriber_count": "104K",
            "verification_elements": [
                "Channel name: Bilal Sirbuland",
                "Handle: @BilalSirbuland",
                "Subscribed button (should show subscribed status)",
                "Bell notification icon",
                "Subscriber count around 104K+",
                "TikTok Shop related content in video titles"
            ]
        }

        logger.info("YouTube Verification AI initialized")

    async def verify_subscription_screenshot(
        self,
        screenshot_data: bytes,
        user_id: str
    ) -> Tuple[AuthorizationResult, Dict[str, Any]]:
        """
        Verify YouTube subscription using AI screenshot analysis

        Args:
            screenshot_data: Raw image bytes
            user_id: User identifier for logging

        Returns:
            Tuple of (result, details)
        """
        try:
            logger.info(f"Starting YouTube verification for user: {user_id}")

            # Validate image
            try:
                image = Image.open(io.BytesIO(screenshot_data))
                if image.size[0] < 300 or image.size[1] < 200:
                    return AuthorizationResult.INVALID_IMAGE, {
                        "reason": "Image too small",
                        "message": "Please provide a larger, clearer screenshot"
                    }
            except Exception as e:
                logger.error(f"Image validation failed: {e}")
                return AuthorizationResult.INVALID_IMAGE, {
                    "reason": "Invalid image format",
                    "message": "Please provide a valid image file"
                }

            # Convert to base64 for Gemini
            image_base64 = base64.b64encode(screenshot_data).decode()

            # Create AI verification prompt
            verification_prompt = f"""
            You are an expert YouTube verification system. Analyze this screenshot to verify if the user is subscribed to the YouTube channel "{self.channel_config['channel_name']}" (@BilalSirbuland).

            REQUIRED VERIFICATION CRITERIA:
            1. Channel name must be "Bilal Sirbuland" or show handle "@BilalSirbuland"
            2. Must show "Subscribed" button (not "Subscribe") - this is CRITICAL
            3. Should show subscriber count around {self.channel_config['expected_subscriber_count']} or higher
            4. Should show bell notification icon (ideally enabled)
            5. Content should be related to TikTok Shop, e-commerce, or business

            ANALYSIS INSTRUCTIONS:
            - Look carefully for the "Subscribed" button vs "Subscribe" button
            - Check if this is actually the correct channel (Bilal Sirbuland)
            - Verify the subscriber count is reasonable (100K+ range)
            - Check for TikTok Shop related content in video titles/descriptions

            Return your analysis in this JSON format:
            {{
                "verification_result": "APPROVED" | "REJECTED",
                "confidence_score": 0.0-1.0,
                "findings": {{
                    "channel_name_match": true/false,
                    "subscribed_status": true/false,
                    "subscriber_count_visible": true/false,
                    "subscriber_count_value": "extracted value or null",
                    "bell_notification": true/false,
                    "tiktok_content_visible": true/false
                }},
                "issues": ["list of any issues found"],
                "reason": "detailed explanation of decision",
                "suggestions": ["what user should do if rejected"]
            }}

            Be strict but fair. The subscription status is the most important criteria.
            """

            # Analyze with Gemini
            response = self.model.generate_content([
                verification_prompt,
                {
                    "mime_type": "image/jpeg",
                    "data": image_base64
                }
            ])

            # Parse AI response
            ai_analysis = self._parse_ai_response(response.text)

            # Make final decision
            result, details = self._make_verification_decision(ai_analysis, user_id)

            # Log verification attempt
            await self._log_verification_attempt(user_id, result, ai_analysis)

            return result, details

        except Exception as e:
            logger.error(f"YouTube verification failed: {str(e)}")
            return AuthorizationResult.REJECTED, {
                "reason": "verification_error",
                "message": "Verification system error. Please try again.",
                "error": str(e)
            }

    def _parse_ai_response(self, ai_text: str) -> Dict[str, Any]:
        """Parse AI response text to extract JSON"""
        try:
            # Try to extract JSON from the response
            import json

            # Find JSON in the response
            start_idx = ai_text.find('{')
            end_idx = ai_text.rfind('}') + 1

            if start_idx != -1 and end_idx != -1:
                json_str = ai_text[start_idx:end_idx]
                return json.loads(json_str)
            else:
                logger.warning("No JSON found in AI response")
                return {"verification_result": "REJECTED", "reason": "AI response parsing failed"}

        except Exception as e:
            logger.error(f"Failed to parse AI response: {e}")
            return {"verification_result": "REJECTED", "reason": "AI response parsing failed"}

    def _make_verification_decision(
        self,
        ai_analysis: Dict[str, Any],
        user_id: str
    ) -> Tuple[AuthorizationResult, Dict[str, Any]]:
        """Make final verification decision based on AI analysis"""

        try:
            verification_result = ai_analysis.get("verification_result", "REJECTED")
            confidence = ai_analysis.get("confidence_score", 0.0)
            findings = ai_analysis.get("findings", {})

            # Check critical criteria
            channel_match = findings.get("channel_name_match", False)
            subscribed = findings.get("subscribed_status", False)

            if verification_result == "APPROVED" and channel_match and subscribed and confidence >= 0.7:
                return AuthorizationResult.APPROVED, {
                    "reason": "subscription_verified",
                    "message": "YouTube subscription successfully verified!",
                    "confidence": confidence,
                    "findings": findings,
                    "ai_analysis": ai_analysis
                }

            # Determine specific rejection reason
            if not channel_match:
                return AuthorizationResult.CHANNEL_NOT_FOUND, {
                    "reason": "wrong_channel",
                    "message": f"Please subscribe to {self.channel_config['channel_name']} channel",
                    "correct_url": self.channel_config["channel_url"],
                    "findings": findings
                }

            if not subscribed:
                return AuthorizationResult.NOT_SUBSCRIBED, {
                    "reason": "not_subscribed",
                    "message": "Please subscribe to the channel and take a new screenshot",
                    "channel_url": self.channel_config["channel_url"],
                    "findings": findings
                }

            if confidence < 0.7:
                return AuthorizationResult.UNCLEAR_IMAGE, {
                    "reason": "unclear_screenshot",
                    "message": "Screenshot unclear. Please provide a clearer image",
                    "suggestions": [
                        "Take screenshot in good lighting",
                        "Ensure subscription status is clearly visible",
                        "Include channel name and subscriber count"
                    ],
                    "findings": findings
                }

            return AuthorizationResult.REJECTED, {
                "reason": "verification_failed",
                "message": "Verification failed. Please check your subscription and try again.",
                "ai_analysis": ai_analysis
            }

        except Exception as e:
            logger.error(f"Decision making failed: {e}")
            return AuthorizationResult.REJECTED, {
                "reason": "decision_error",
                "message": "Verification system error"
            }

    async def _log_verification_attempt(
        self,
        user_id: str,
        result: AuthorizationResult,
        ai_analysis: Dict[str, Any]
    ):
        """Log verification attempt for monitoring"""
        try:
            log_entry = {
                "user_id": user_id,
                "timestamp": datetime.now().isoformat(),
                "result": result.value,
                "confidence": ai_analysis.get("confidence_score", 0.0),
                "findings": ai_analysis.get("findings", {}),
                "reason": ai_analysis.get("reason", "")
            }

            logger.info(f"YouTube verification logged: {log_entry}")

            # In production, store in database for analytics

        except Exception as e:
            logger.error(f"Failed to log verification: {e}")

    async def get_verification_instructions(self) -> Dict[str, Any]:
        """Get detailed verification instructions for users"""
        return {
            "channel_info": self.channel_config,
            "instructions": [
                f"1. Visit {self.channel_config['channel_url']}",
                "2. Click the Subscribe button and enable notifications (bell icon)",
                "3. Take a clear screenshot showing:",
                "   - Channel name (Bilal Sirbuland)",
                "   - Subscribed button (not Subscribe)",
                "   - Subscriber count",
                "   - Bell notification icon",
                "4. Upload the screenshot for verification"
            ],
            "tips": [
                "Use good lighting for clear screenshots",
                "Include the full channel header in your screenshot",
                "Make sure the subscription status is clearly visible",
                "Ensure your browser is not in incognito mode"
            ]
        }

# Global instance
youtube_verification_ai = YouTubeVerificationAI()