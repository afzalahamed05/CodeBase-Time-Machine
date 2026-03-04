import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Explicitly pass the key (instead of relying on default env lookup)
groq_key = os.getenv("GROQ_API_KEY")

if not groq_key:
    raise ValueError("GROQ_API_KEY not found in environment variables!")

client = OpenAI(
    api_key=groq_key,                           # ← pass it here explicitly
    base_url="https://api.groq.com/openai/v1"
)

def explain_file(file_obj):
    content = file_obj.get("content", "")
    content = content[:2500]   # Keep your original limit

    prompt = f"""
You are a Software developer.

Explain the following file in SIMPLE English.

Rules:
- Use ONLY the code provided.
- Do NOT invent components.
- Do NOT switch language.
- Do NOT rewrite the code.
- Maximum 150 words.
- No introduction or conclusion.
- No markdown.
- Be direct and technical.

File path:
{file_obj.get("path")}

Code:
{content}

Explain what this file does.
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",   # Best quality model (excellent for React code)
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=300
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        return f"Groq error: {str(e)}"