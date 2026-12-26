"""Checks that your AI key and model work and can call tools."""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"])
tools = [{"type": "function", "function": {
    "name": "get_dish", "description": "Look up a dish by name",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}}]
reply = client.chat.completions.create(
    model=os.environ["LLM_MODEL"], tools=tools, tool_choice="auto",
    messages=[{"role": "user", "content": "Look up the dish paneer tikka"}])
msg = reply.choices[0].message
if msg.tool_calls:
    print("OK, the model can call tools:", msg.tool_calls[0].function.name, msg.tool_calls[0].function.arguments)
else:
    print("The model did not call the tool. It said:", msg.content)