import os
import json
import copy
from dotenv import load_dotenv

load_dotenv()

USE_MOCK = os.getenv("USE_MOCK_LLM", "true").lower() == "true"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")


def call_llm(system_prompt: str, user_message: str, mock_response: dict) -> dict:
    if USE_MOCK or not OPENAI_API_KEY:
        print("  [LLM] Using mock response")
        return copy.deepcopy(mock_response)

    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    return json.loads(response.choices[0].message.content)
