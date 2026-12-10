from tkinter import Image

from models.schema import AgentSchema 
from utils.llm_pick import pick_llm
from langchain_core.messages import HumanMessage
from utils.database import DatabaseUtils
from models.schema import JudgeSchema
from langgraph.graph import StateGraph ,START,END




def curated_ques(state: AgentSchema) -> AgentSchema:
    user_question = state.user_question
    llm = pick_llm("low")
    response = llm.invoke(f"currate the following question : {user_question}")

    state.curated_ques = response 
    state.messages  = state.messages + HumanMessage(content=f"{response}")
    return state




def prompt_query_context(state:AgentSchema)-> AgentSchema:

    curated_question  = state.curated_ques 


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
            You are an SQL analyst agent. Your task is to provide a final answer to the user based on the execution result of the SQL query and the user's original question. The final answer should be concise, clear, and directly address the user's query. Avoid including any SQL code or technical details in the final answer. The final answer should be in a user-friendly format that is easy to understand. If the execution result is empty or does not provide a clear answer to the user's question, explain this in the final answer.
            Here is the execution result: {execution_result}
            Here is the user's original question: {curated_question}
            """



    llm_response = llm.invoke(prompt).content

    state.final_answer = llm_response

    return state







###-------------------------------------- Graph Building --------------------------------------###



sql_agent_graph = StateGraph(AgentSchema)

sql_agent_graph.add_node(curated_ques,name="cuerate_question")
sql_agent_graph.add_node(prompt_query_context,name="promt_query_context")
sql_agent_graph.add_node(generate_sql_query,name="generate_sql_query")
sql_agent_graph.add_node(is_safe_sql,name="is_safe_sql")
sql_agent_graph.add_node(canceled_sql,name="canceled_sql")
sql_agent_graph.add_node(execute_sql_query,name="execute_sql_query")
sql_agent_graph.add_node(represent_final_answer,name="represent_final_answer")



# Edges 


sql_agent_graph.add_edge(START,"curated_ques")
sql_agent_graph.add_edge("curated_ques","prompt_query_context")
sql_agent_graph.add_edge("prompt_query_context","generate_sql_query")
sql_agent_graph.add_edge("generate_sql_query","is_safe_sql")
sql_agent_graph.add_edge("is_safe_sql","canceled_sql",condition=lambda state: state.is_safe == "No")
sql_agent_graph.add_edge("is_safe_sql","execute_sql_query",condition=lambda state: state.is_safe == "Yes")
sql_agent_graph.add_edge("execute_sql_query","represent_final_answer")
sql_agent_graph.add_edge("canceled_sql",END)



if __name__ == "__main__":

    sql_analyst = sql_agent_graph.compile()
    input_schema = AgentSchema(
        messages=[],
        user_question="What is the average age of users in the database?",
        curated_ques="",
        prompt_query_context="",
        generated_sql_query="",
        is_safe="",
        comments="",
        sql_query_execution_result="",
        final_answer=""
    )



    sql_analyst_response = sql_analyst.invoke(input_schema)

    print(sql_analyst_response)['messages']


    print("*************************************************")


    print(sql_analyst_response['generated_sql_query'])

    print("*************************************************")


    print(sql_analyst_response['sql_query_execution_result'])


    print("*************************************************")


    print(sql_analyst_response['prompt_query_context'])


    


