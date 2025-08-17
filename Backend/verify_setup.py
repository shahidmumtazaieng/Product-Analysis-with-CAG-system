#!/usr/bin/env python3
"""
Quick setup verification script for RAG Product Analysis System
Tests API keys and environment configuration before running the full system.
"""

import os
import sys
from dotenv import load_dotenv
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def verify_setup():
    """Verify that all necessary components are configured correctly"""
    
    print("🔍 RAG Product Analysis System - Setup Verification")
    print("=" * 60)
    
    # Load environment variables
    load_dotenv()
    
    # Test results
    tests_passed = 0
    tests_total = 0
    issues = []
    
    # 1. Check API Keys
    print("\n📋 Checking API Keys...")
    
    api_keys = {
        'OPENAI_API_KEY': 'OpenAI (for LLM and embeddings)',
        'GEMINI_API_KEY': 'Google Gemini (backup LLM)',  
        'GOOGLE_API_KEY': 'Google API (compatibility)',
        'BRIGHT_DATA_API_KEY': 'Bright Data (web scraping)',
        'BRIGHT_DATA_API_TOKEN': 'Bright Data Token',
        'API_TOKEN': 'Generic API Token'
    }
    
    for key, description in api_keys.items():
        tests_total += 1
        value = os.getenv(key)
        if value and value != f'your_{key.lower()}_here' and len(value) > 10:
            print(f"  ✅ {key}: {description} - Configured")
            tests_passed += 1
        else:
            print(f"  ❌ {key}: {description} - Missing or invalid")
            issues.append(f"Missing or invalid {key}")
    
    # 2. Check Bright Data specific configuration
    print("\n🌐 Checking Bright Data Configuration...")
    bright_data_config = {
        'WEB_UNLOCKER_ZONE': 'unblocker',
        'BROWSER_ZONE': 'scraping_browser'
    }
    
    for key, expected in bright_data_config.items():
        tests_total += 1
        value = os.getenv(key)
        if value == expected:
            print(f"  ✅ {key}: {value}")
            tests_passed += 1
        else:
            print(f"  ❌ {key}: Expected '{expected}', got '{value}'")
            issues.append(f"Incorrect {key} configuration")
    
    # 3. Check Firebase Configuration
    print("\n🔥 Checking Firebase Configuration...")
    firebase_keys = {
        'FIREBASE_PROJECT_ID': 'Firebase Project ID',
        'FIREBASE_API_KEY': 'Firebase API Key',
        'FIREBASE_AUTH_DOMAIN': 'Firebase Auth Domain'
    }
    
    for key, description in firebase_keys.items():
        tests_total += 1
        value = os.getenv(key)
        if value and len(value) > 5:
            print(f"  ✅ {key}: {description} - Configured")
            tests_passed += 1
        else:
            print(f"  ❌ {key}: {description} - Missing")
            issues.append(f"Missing {key}")
    
    # 4. Check Virtual Environment
    print("\n🐍 Checking Python Virtual Environment...")
    tests_total += 1
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print(f"  ✅ Virtual environment active: {sys.prefix}")
        tests_passed += 1
    else:
        print(f"  ⚠️  Virtual environment not detected - make sure to activate .venv")
        issues.append("Virtual environment not active")
    
    # 5. Test imports
    print("\n📦 Testing Critical Imports...")
    critical_imports = [
        ('fastapi', 'FastAPI web framework'),
        ('langchain_community', 'LangChain Community'),
        ('openai', 'OpenAI client'),
        ('google.generativeai', 'Google Generative AI'),
        ('firebase_admin', 'Firebase Admin SDK')
    ]
    
    for module, description in critical_imports:
        tests_total += 1
        try:
            __import__(module)
            print(f"  ✅ {module}: {description}")
            tests_passed += 1
        except ImportError as e:
            print(f"  ❌ {module}: {description} - Import failed")
            issues.append(f"Missing dependency: {module}")
    
    # 6. Test file structure
    print("\n📁 Checking File Structure...")
    required_files = [
        ('app.py', 'Main FastAPI application'),
        ('conversational_rag_system.py', 'RAG conversation system'),
        ('api_key_management.py', 'API key manager'),
        ('product_analysis_tools.py', 'Analysis tools'),
        ('requirements.txt', 'Dependencies file')
    ]
    
    for filename, description in required_files:
        tests_total += 1
        if os.path.exists(filename):
            print(f"  ✅ {filename}: {description}")
            tests_passed += 1
        else:
            print(f"  ❌ {filename}: {description} - Missing")
            issues.append(f"Missing file: {filename}")
    
    # Final Results
    print("\n" + "=" * 60)
    print(f"📊 Setup Verification Results")
    print(f"Tests Passed: {tests_passed}/{tests_total}")
    print(f"Success Rate: {(tests_passed/tests_total)*100:.1f}%")
    
    if tests_passed == tests_total:
        print("\n🎉 SETUP VERIFICATION PASSED!")
        print("✅ Your system is ready to run!")
        print("\nNext steps:")
        print("1. Run: python test_integration.py")
        print("2. Start backend: uvicorn app:app --host 127.0.0.1 --port 8000 --reload")
        print("3. Start frontend: npm run dev (in TTS-Sirbuland-GPT directory)")
        return True
    else:
        print(f"\n⚠️  SETUP VERIFICATION INCOMPLETE ({len(issues)} issues found)")
        print("\n🔧 Issues to fix:")
        for i, issue in enumerate(issues, 1):
            print(f"{i}. {issue}")
        
        print("\n💡 Quick fixes:")
        print("• Missing API keys: Add them to your .env file")
        print("• Missing dependencies: pip install -r requirements.txt")
        print("• Missing files: Ensure you have all project files")
        print("• Virtual environment: Activate with .venv\\Scripts\\Activate.ps1")
        
        return False

if __name__ == "__main__":
    try:
        success = verify_setup()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"Verification script failed: {str(e)}")
        sys.exit(1)
