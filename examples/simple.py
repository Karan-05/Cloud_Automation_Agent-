"""
Setup:
1. Configure Google Cloud Vertex AI credentials in .env file:
   - GOOGLE_CLOUD_PROJECT=your-project-id
   - GOOGLE_CLOUD_LOCATION=us-central1
   - GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
2. Make sure Vertex AI API is enabled in your GCP project
"""

import os
import asyncio
from dotenv import load_dotenv
import vertexai
from google.oauth2 import service_account

from browser_use import Agent, ChatGoogle

load_dotenv()

async def main():
	# Load Vertex AI configuration from environment
	project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
	location = os.getenv('GOOGLE_CLOUD_LOCATION', 'us-central1')
	credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
	
	if not project_id:
		raise ValueError('GOOGLE_CLOUD_PROJECT is not set in .env file')
	
	if not credentials_path:
		raise ValueError('GOOGLE_APPLICATION_CREDENTIALS is not set in .env file')
	
	if not os.path.exists(credentials_path):
		raise FileNotFoundError(f'Credentials file not found: {credentials_path}')
	
	# Load service account credentials with proper scopes for Vertex AI
	credentials = service_account.Credentials.from_service_account_file(
		credentials_path,
		scopes=['https://www.googleapis.com/auth/cloud-platform']
	)
	
	# Initialize Vertex AI BEFORE creating the ChatGoogle instance
	# This ensures proper authentication and scope handling
	vertexai.init(project=project_id, location=location, credentials=credentials)
	
	# Initialize Gemini model via Vertex AI
	# Using gemini-2.5-flash for fast, cost-effective automation
	# When vertexai.init() is called first, ChatGoogle will detect it automatically
	llm = ChatGoogle(
		model='gemini-2.5-flash',  # Fast and cost-effective
		vertexai=True,  # Enable Vertex AI
		project=project_id,
		location=location,
		temperature=0.0,  # Deterministic for automation
	)
	
	# Create browser-use agent
	agent = Agent(
		task='Find the number of stars of the following repos: browser-use, playwright, stagehand, react, nextjs',
		llm=llm,
	)
	
	# Run the agent
	history = await agent.run(max_steps=100)
	
	# Print results
	print(f"\n✅ Task completed!")
	print(f"Visited {len(history.urls())} URLs")
	print(f"Took {history.number_of_steps()} steps")
	
	if history.final_result():
		print(f"\nFinal result: {history.final_result()}")

if __name__ == '__main__':
	asyncio.run(main())
