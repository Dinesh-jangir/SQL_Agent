from models.schema import AgentSchema 
from utils.llm_pick import pick_llm
from langchain_core.messages import HumanMessage
from utils.database import DatabaseUtils
from models.schema import JudgeSchema


def cuerat_question(state: AgentSchema) -> AgentSchema:
    user_question = state.user_question
    llm = pick_llm("low")
    response = llm.invoke(f"currate the following question : {user_question}")

    state.curated_ques = response 
    state.messages  = state.messages + HumanMessage(content=f"{response}")
    return state




def promt_query_context(state:AgentSchema)-> AgentSchema:

    curated_question  = state.cuerated_ques 


    obj = DatabaseUtils()

    schema_info = obj.schema_details("public")

    prompt = f"""
    You are an SQL analyst agent. Your task is to convert the user's natural language query into Postgres SQL query that can be executed on the database. You are provided with the user's original query and the schema details of the database, including table names, column names, data types, and sample data for each table so that you can understand the structure of the database and generate an accurate SQL query.
    Unless user explicitly asks for specific number of rows, always limit the output to 10 rows.
    Note - Just generate the SQL query without any explanation or additional text because this query will be executed directly on the database. So, the output should be SQL ready to be executed without any modifications.
    User's Original Query: {curated_question}

    Database Schema Details:
    {schema_info} """

    state.prompt_query_context = prompt


    return state


## Generate sql query Node 

def generate_sql_query(state: AgentSchema) -> AgentSchema:

    prompt = state.prompt_query_context
    llm = pick_llm("medium")

    generated_sql_query = llm.invoke(prompt)
    state.generated_sql_query = generated_sql_query
    return state




def is_safe_sql(state: AgentSchema) -> AgentSchema:
    sql_query = state.generated_sql_query

    llm = pick_llm("medium")

    llm_judge = llm.str_structured_output(JudgeSchema)

    prompt = f"""
            You are an SQL Judge for data security. Your task is to determine whether the SQL query is safe or not. The SQL query should only be used for data retrieval and should not modify the database in any way. Neither the SQL query nor the prompt should contain any SQL commands that can modify the database, such as INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, or any other commands that can change the structure or content of the database. If the SQL query is safe, respond with 'Yes' otherwise respond with 'No'. Additionally, provide comments explaining your decision.
            Here's the SQL query to evaluate:
            {sql_query}"""

    response = llm_judge.invoke(prompt).model_dump()

    state.is_safe_response = response['answer']

    state.comments = response['comments']
    return state



def canceled_sql(state: AgentSchema) -> AgentSchema:

    comments = state.comments

    state.final_answer = f"The generated SQL query is not safe to execute. The reason is: {comments}. Therefore, the SQL query execution has been canceled."

    return state



def execute_sql_query(state: AgentSchema) -> AgentSchema:

    sql_query = state.generated_sql_query

    obj = DatabaseUtils()

    execution_result = obj.execute_sql_query(sql_query)

    state.sql_query_execution_result = execution_result

    return state




def represent_final_answer(state: AgentSchema) -> AgentSchema:

    execution_result = state.sql_query_execution_result

    curated_question = state.curated_ques

    llm = pick_llm("low")

    prompt = f"""


