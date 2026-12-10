import os 
import sys

from utils.database import DatabaseUtils
from utils.llm_pick import pick_llm
from models.schema import AgentSchema,JudgeSchema
from langchain_core.messages import HumanMessage



llm = pick_llm("low")

llm_judge = llm.str_structured_output(JudgeSchema)

sql_query = "SELECT * FROM users WHERE age > 30;"


prompt = f"""
You are an SQL Judge for data security. Your task is to determine whether the SQL query is safe or not. The SQL query should only be used for data retrieval and should not modify the database in any way. Neither the SQL query nor the prompt should contain any SQL commands that can modify the database, such as INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, or any other commands that can change the structure or content of the database. If the SQL query is safe, respond with 'Yes' otherwise respond with 'No'. Additionally, provide comments explaining your decision.
Here's the SQL query to evaluate:
{sql_query}"""



response = llm_judge.invoke(prompt).model_dump()

print(response)


