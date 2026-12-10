from langchain_openai import OpenAI

from dotenv import load_dotenv
load_dotenv()

def llm_pick(level: str) -> OpenAI:
    if level == "low":
        return OpenAI(model_name="gpt-5.6-luna", temperature=0)
    elif level == "medium":
        return OpenAI(model_name="gpt-5.6-terra", temperature=0)
    elif level == "high":
        return OpenAI(model_name="gpt-5.6-sol", temperature=0.9)
    else:
        raise ValueError("Invalid level. Choose from 'low', 'medium', or 'high'.")



obj  = llm_pick("low")
print(obj.invoke("what is the capital of france?"))



