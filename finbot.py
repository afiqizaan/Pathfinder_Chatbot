from utils.setup_verification import setup_verification, reset_session_state
from utils.cognito_auth import verify_access_token
from components.sign_out import sign_out
from utils.navigator import navigate_to
from utils.status import PageStatus
from streamlit_chat import message
from langchain.prompts import PromptTemplate
from langchain_openai.embeddings import AzureOpenAIEmbeddings
from langchain_openai.chat_models import AzureChatOpenAI
from langchain.chains import RetrievalQA
from langchain.vectorstores import FAISS

import os
import openai
import streamlit as st
from dotenv import load_dotenv


def main():
    try:
        verify_access_token(st.session_state.access_token)

        load_dotenv()

        # Set up Azure OpenAI API configuration
        openai.api_type = "azure"
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        openai.api_version = "2023-05-15"
        openai.api_key = os.getenv("AZURE_OPENAI_API_KEY")

        # Load embeddings
        embeddings = AzureOpenAIEmbeddings(
            azure_deployment="OpenAISophiaADA",
            openai_api_version="2023-05-15",
        )

        # User authentication (simple example)
        allowed_passwords = ["pass123"]  # List of allowed passwords

        # Sign-out button
        if st.sidebar.button("Log Out", on_click=sign_out) and \
                st.session_state.logged_in_user is None:
            return navigate_to(PageStatus.SIGN_IN)

        # Set default role to "General User"
        if 'user_role' not in st.session_state:
            st.session_state['user_role'] = "General User"

        # User role selection with buttons in the sidebar
        st.sidebar.write("Select your role:")
        if st.sidebar.button("General User"):
            st.session_state['user_role'] = "General User"
        if st.sidebar.button("Procurement Internal Team"):
            st.session_state['user_role'] = "Procurement Internal Team"

        user_role = st.session_state['user_role']

        # Clear chat history when the user changes roles
        if 'previous_role' in st.session_state and st.session_state['previous_role'] != user_role:
            st.session_state['history'] = []
            st.session_state['generated'] = ["Hello! Feel free to ask me anything about finance 🤗"]
            st.session_state['past'] = ["Hey! 👋"]

        st.session_state['previous_role'] = user_role

        access_granted = False

        if user_role == "Procurement Internal Team":
            user_password = st.text_input("Enter your password to access the chatbot:", type="password")
            if user_password:
                if user_password in allowed_passwords:
                    access_granted = True
                else:
                    st.write("Incorrect password. Please try again.")
        else:
            access_granted = True

        if access_granted:
            # Define welcome messages based on user roles
            welcome_messages = {
                "General User": "Welcome to the Finance Chatbot! How can I assist you today?",
                "Procurement Internal Team": "Welcome, Procurement Internal Team! How can I help with your queries?"
            }
            
            # Set the welcome message based on user role
            st.title(welcome_messages.get(user_role, "Welcome to the Finance Chatbot!"))

            # Load the appropriate FAISS database based on user role
            if user_role == "Procurement Internal Team":
                vectorstore_faiss = FAISS.load_local("./faiss-db-procurement", embeddings, allow_dangerous_deserialization=True)
            else:
                vectorstore_faiss = FAISS.load_local("./faiss-db-general", embeddings, allow_dangerous_deserialization=True)

            # Initialize the language model
            llm = AzureChatOpenAI(
                azure_deployment="OpenAISophiaGPT4o",
                azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                openai_api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                api_version="2023-05-15",
                verbose=False,
                temperature=0.3,
            )

            PROMPT_TEMPLATE = """You are an AI Assistant. Given the following context:
            {context}

            Answer the following question:
            {question}

            Assistant:"""

            PROMPT = PromptTemplate(
                template=PROMPT_TEMPLATE, input_variables=["context", "question"]
            )

            qa = RetrievalQA.from_chain_type(
                llm=llm, 
                chain_type="stuff", 
                retriever=vectorstore_faiss.as_retriever(
                    search_type="similarity", search_kwargs={"k": 10}  # Increased k value
                ),
                verbose=False,
                return_source_documents=True,
                chain_type_kwargs={"prompt": PROMPT},
            )

            def conversational_chat(query):
                try:
                    result = qa({"query": query})
                    response = result.get("result", "Let's try another question or rephrase that one!")
                    st.session_state['history'].append((query, response))
                    return response
                except ValueError as e:
                    return f"An error occurred: {e}"

            # Chat history initialization
            if 'history' not in st.session_state:
                st.session_state['history'] = []

            if 'generated' not in st.session_state:
                st.session_state['generated'] = ["Hello! Feel free to ask me anything about finance 🤗"]

            if 'past' not in st.session_state:
                st.session_state['past'] = ["Hey! 👋"]

            # Container for the chat history
            response_container = st.container()
            # Container for the user's text input
            container = st.container()

            with container:
                with st.form(key='my_form', clear_on_submit=True):
                    user_input = st.text_input("Query:", placeholder="Ask about your question here :)", key='input')
                    submit_button = st.form_submit_button(label='Send')

                if submit_button and user_input:
                    output = conversational_chat(user_input)
                    st.session_state['past'].append(user_input)
                    st.session_state['generated'].append(output)

            if st.session_state['generated']:
                with response_container:
                    for i in range(len(st.session_state['generated'])):
                        message(st.session_state["past"][i], is_user=True, key=str(i) + '_user', avatar_style="big-smile")
                        message(st.session_state['generated'][i], key=str(i), avatar_style="thumbs" if user_role == "General User" else "icons")

    except Exception as e:
        st.error("Session expired. Please log in again.")
        reset_session_state()


if __name__ == "__main__":
    setup_verification(main)