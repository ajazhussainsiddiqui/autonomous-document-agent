import os
from dotenv import load_dotenv
from langchain_litellm import ChatLiteLLM

load_dotenv()

# you can use cloud model too 

MODEL_NAME = "ollama/dolphin-phi:latest"  # "ollama/gemma4:e2b"

model = ChatLiteLLM(model=MODEL_NAME)