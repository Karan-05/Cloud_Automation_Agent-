# Gemini Setup Guide for Browser-Use with Vertex AI

This guide will help you set up Google's Gemini models via Vertex AI to use with Browser-Use for browser automation tasks.

## Overview

**WHAT**: This guide covers setting up Gemini models (`gemini-2.5-pro` and `gemini-2.5-flash`) through Google Cloud Vertex AI  
**WHY**: Vertex AI provides enterprise-grade access to Gemini models with better rate limits and reliability  
**HOW**: We'll use a compatibility wrapper (`ChatVertexAICompat`) that works around LangChain version conflicts

## Prerequisites

- Google Cloud Platform (GCP) account
- A GCP project with Vertex AI API enabled
- Python 3.11+ installed
- Basic understanding of GCP service accounts

## Step 1: Install Required Dependencies

**WHAT**: Install the Vertex AI SDK and authentication libraries  
**WHY**: These packages provide the interface to Google's Vertex AI service  
**HOW**: Use `uv` (recommended) or `pip` to install the packages

```bash
# Using uv (recommended)
uv pip install google-cloud-aiplatform vertexai

# Or using pip
pip install google-cloud-aiplatform vertexai
```

## Step 2: Set Up Google Cloud Project

**WHAT**: Create a GCP project and enable Vertex AI API  
**WHY**: Vertex AI API must be enabled to access Gemini models  
**HOW**: Follow these steps:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Vertex AI API:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Vertex AI API"
   - Click "Enable"

## Step 3: Create Service Account and Download Credentials

**WHAT**: Create a service account and download its JSON key file  
**WHY**: Service accounts provide secure authentication without user credentials  
**HOW**: 

1. Go to "IAM & Admin" > "Service Accounts"
2. Click "Create Service Account"
3. Give it a name (e.g., "browser-use-vertex-ai")
4. Grant it the "Vertex AI User" role
5. Click "Done"
6. Click on the created service account
7. Go to "Keys" tab > "Add Key" > "Create new key"
8. Choose "JSON" format and download the key file
9. Save it securely (e.g., `~/path/to/your-service-account-key.json`)

## Step 4: Configure Environment Variables

**WHAT**: Set up environment variables for GCP project and credentials  
**WHY**: The compatibility wrapper reads these to authenticate and initialize Vertex AI  
**HOW**: Add these to your `.env` file:

```bash
# Required: Your GCP Project ID
GOOGLE_CLOUD_PROJECT=your-project-id

# Optional: GCP region (defaults to us-central1 if not set)
GOOGLE_CLOUD_LOCATION=us-central1

# Required: Path to your service account JSON key file
GOOGLE_APPLICATION_CREDENTIALS=/path/to/your-service-account-key.json
```

**Example `.env` file:**
```bash
GOOGLE_CLOUD_PROJECT=my-browser-use-project
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_APPLICATION_CREDENTIALS=/home/user/keys/browser-use-key.json
```

## Step 5: Use the Compatibility Wrapper

**WHAT**: Import and use `ChatVertexAICompat` wrapper class  
**WHY**: This wrapper works around LangChain version incompatibilities with Vertex AI  
**HOW**: The wrapper is located in `examples/vertex_ai_compat.py`

### Basic Usage Example

```python
import os
import sys
import asyncio
from dotenv import load_dotenv

# Add examples directory to path to import the compatibility wrapper
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'examples'))

from vertex_ai_compat import ChatVertexAICompat
from browser_use import Agent

# Load environment variables
load_dotenv()

async def main():
    # Initialize Gemini model via Vertex AI
    llm = ChatVertexAICompat(
        model_name="gemini-2.5-pro",  # or "gemini-2.5-flash" for faster/cheaper
        temperature=0.5,
    )
    
    # Create browser-use agent
    agent = Agent(
        task="Find the number 1 post on Show HN",
        llm=llm,
    )
    
    # Run the agent
    await agent.run()

if __name__ == "__main__":
    asyncio.run(main())
```

## Available Model Variants

**WHAT**: Two Gemini model options available through Vertex AI  
**WHY**: Different models offer different trade-offs between speed, cost, and capability  
**HOW**: Choose based on your needs:

### gemini-2.5-pro
- **Best for**: Complex reasoning tasks, high accuracy requirements
- **Speed**: Slower but more capable
- **Cost**: Higher cost per token
- **Use case**: Complex browser automation tasks requiring deep reasoning

### gemini-2.5-flash
- **Best for**: Fast, cost-effective automation
- **Speed**: Faster response times
- **Cost**: Lower cost per token
- **Use case**: Simple to moderate browser automation tasks

## Advanced Configuration

### Manual Vertex AI Initialization

**WHAT**: Initialize Vertex AI separately before creating the LLM  
**WHY**: Useful when you need more control over initialization  
**HOW**: 

```python
import vertexai
from google.oauth2 import service_account
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize Vertex AI manually
project = os.getenv("GOOGLE_CLOUD_PROJECT")
location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

if credentials_path and os.path.exists(credentials_path):
    credentials = service_account.Credentials.from_service_account_file(
        credentials_path
    )
    vertexai.init(project=project, location=location, credentials=credentials)
else:
    vertexai.init(project=project, location=location)

# Now create the LLM (it will detect Vertex AI is already initialized)
llm = ChatVertexAICompat(model_name="gemini-2.5-pro")
```

### Using with Callbacks

**WHAT**: Add callback handlers to monitor LLM interactions  
**WHY**: Useful for debugging, logging, or monitoring LLM usage  
**HOW**: 

```python
from langchain.callbacks.base import BaseCallbackHandler

class MyCallback(BaseCallbackHandler):
    def on_llm_start(self, serialized, prompts, **kwargs):
        print(f"LLM started with prompt: {prompts[0][:100]}...")
    
    def on_llm_end(self, response, **kwargs):
        print(f"LLM completed: {len(response.generations[0][0].text)} chars")

llm = ChatVertexAICompat(
    model_name="gemini-2.5-pro",
    callbacks=[MyCallback()],
)
```

### Custom Temperature and Parameters

**WHAT**: Adjust model behavior with temperature and other parameters  
**WHY**: Temperature controls randomness (0.0 = deterministic, 1.0 = creative)  
**HOW**: 

```python
llm = ChatVertexAICompat(
    model_name="gemini-2.5-pro",
    temperature=0.1,  # Lower = more deterministic
    max_retries=6,    # Number of retry attempts on failure
)
```

## Testing Your Setup

**WHAT**: Verify that your Vertex AI setup is working correctly  
**WHY**: Catch configuration issues before running complex browser automation tasks  
**HOW**: Run the test script:

```bash
cd examples
python test_gemini_vertexai.py
```

This will test:
- ✅ Vertex AI initialization
- ✅ Direct SDK usage
- ✅ Compatibility wrapper
- ✅ Callbacks
- ✅ Both model variants (gemini-2.5-pro and gemini-2.5-flash)

Expected output:
```
============================================================
Test Summary
============================================================
✓ PASS: Initialization
✓ PASS: Vertex AI SDK
✓ PASS: Compatibility Wrapper
✓ PASS: Callbacks
✓ PASS: Model Variants

Total: 5/5 tests passed
🎉 All tests passed! Gemini API is working correctly.
```

## Troubleshooting

### Error: "GOOGLE_CLOUD_PROJECT not set"
**Solution**: Make sure your `.env` file contains `GOOGLE_CLOUD_PROJECT=your-project-id`

### Error: "Credentials file not found"
**Solution**: Verify the path in `GOOGLE_APPLICATION_CREDENTIALS` is correct and the file exists

### Error: "Vertex AI API not enabled"
**Solution**: Enable the Vertex AI API in your GCP project's API Library

### Error: "Permission denied"
**Solution**: Ensure your service account has the "Vertex AI User" role

### Model not found errors
**Solution**: Verify you're using the correct model names:
- ✅ `gemini-2.5-pro`
- ✅ `gemini-2.5-flash`
- ❌ Don't use older model names like `gemini-pro` or `gemini-1.5-flash`

## Complete Example: Browser Automation with Gemini

```python
#!/usr/bin/env python
"""
Complete example: Using Gemini via Vertex AI with Browser-Use
"""
import os
import sys
import asyncio
from dotenv import load_dotenv

# Add examples directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'examples'))

from vertex_ai_compat import ChatVertexAICompat
from browser_use import Agent, Browser

load_dotenv()

async def main():
    # Initialize Gemini model
    llm = ChatVertexAICompat(
        model_name="gemini-2.5-flash",  # Fast and cost-effective
        temperature=0.0,  # Deterministic for automation
    )
    
    # Optional: Configure browser
    browser = Browser(
        headless=False,  # Set to True for headless mode
        window_size={'width': 1280, 'height': 720},
    )
    
    # Create agent with task
    agent = Agent(
        task="Go to https://news.ycombinator.com and find the top 3 stories",
        llm=llm,
        browser=browser,
    )
    
    # Run the agent
    history = await agent.run(max_steps=50)
    
    # Access results
    print(f"\n✅ Task completed!")
    print(f"Visited {len(history.urls())} URLs")
    print(f"Took {history.number_of_steps()} steps")
    
    if history.final_result():
        print(f"\nFinal result: {history.final_result()}")

if __name__ == "__main__":
    asyncio.run(main())
```

## Summary

**WHAT**: You've learned how to set up Gemini models via Vertex AI for Browser-Use  
**WHY**: Vertex AI provides reliable, enterprise-grade access to Gemini models  
**HOW**: 
1. Install dependencies (`google-cloud-aiplatform`, `vertexai`)
2. Set up GCP project and enable Vertex AI API
3. Create service account and download credentials
4. Configure environment variables in `.env`
5. Use `ChatVertexAICompat` wrapper with Browser-Use Agent
6. Choose between `gemini-2.5-pro` (powerful) or `gemini-2.5-flash` (fast/cheap)

## Additional Resources

- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)
- [Gemini Model Documentation](https://cloud.google.com/vertex-ai/docs/generative-ai/model-reference/gemini)
- [Browser-Use Documentation](https://docs.browser-use.com)
- [Test Script](./examples/test_gemini_vertexai.py) - Verify your setup

---

**Note**: Model names are updated to reflect current Vertex AI offerings (`gemini-2.5-pro` and `gemini-2.5-flash`). Always check the [Vertex AI model reference](https://cloud.google.com/vertex-ai/docs/generative-ai/model-reference/gemini) for the latest available models.

