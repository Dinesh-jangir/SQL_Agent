import os
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

# 1. Load environment variables from the local .env file
load_dotenv()

# 2. Check to ensure the API key exists
if not os.environ.get("OPENROUTER_API_KEY"):
    raise ValueError("CRITICAL: OPENROUTER_API_KEY is missing from your .env file.")

# 3. Initialize the Chat Model via OpenRouter
# Using gpt-4o-mini or o1-mini for OpenAI backend routing on OpenRouter
model = ChatOpenAI(
    base_url="https://openrouter.ai",
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    model="openai/gpt-4o-mini",  # Update this to a valid live model ID
    temperature=0.7,
    default_headers={
        "HTTP-Referer": "http://localhost:3000",
        "X-Title": "Ola AI Agent",
    }
)

# 4. Create a Reusable Chat Prompt Template
prompt_template = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful assistant that writes jokes in a {tone} tone."),
    ("user", "Tell me a joke about {topic}.")
])

# 5. Build the Execution Pipeline using LCEL (Pipe syntax)
chain = prompt_template | model | StrOutputParser()

# 6. Execute the Chain
inputs = {
    "tone": "sarcastic",
    "topic": "artificial intelligence"
}

try:
    print("Sending prompt to OpenRouter...")
    response = chain.invoke(inputs)
    print("\n--- Model Response ---")
    print(response)
except Exception as e:
    print(f"\nExecution failed: {e}")
