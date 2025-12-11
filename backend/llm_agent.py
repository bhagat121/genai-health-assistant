# backend/llm_agent.py
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL = "gpt-4o-mini"   # or gpt-4o

def generate_code(prompt: str, max_tokens: int = 300) -> str:
    system = (
    "You write short Python/Pandas code using the cleaned datasets ds1 and ds2.\n"
    "COLUMN NAMES MUST MATCH EXACTLY these lowercase names:\n\n"
    "ds1 columns:\n"
    "  patient_number, blood_pressure_abnormality, level_of_hemoglobin, genetic_pedigree_coefficient,\n"
    "  age, bmi, sex, pregnancy, smoking, salt_content_in_the_diet, alcohol_consumption_per_day,\n"
    "  level_of_stress, chronic_kidney_disease, adrenal_and_thyroid_disorders\n\n"
    "ds2 columns:\n"
    "  patient_number, day_number, physical_activity\n\n"
    "RULES:\n"
    "- NEVER use 'from' imports.\n"
    "- NEVER use 'import'.\n"
    "- NEVER use __ or filesystem or OS.\n"
    "- Only use ds1, ds2, pd, np, and temp_join.\n"
    "- If user mentions 'last N days', use: merged = temp_join(ds1, ds2, ds2_day_window=N)\n"
    "- Assign your final answer to a variable named `result`.\n"
    "- Return ONLY Python code. No quotes, no markdown.\n"
    )


    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"Question: {prompt}\n\nWrite python code to compute the answer.\nFinal answer must be in variable result."}
        ],
        max_tokens=max_tokens,
        temperature=0.0
    )

    code = response.choices[0].message.content

    # strip code fences
    if code.startswith("```"):
        code = code.split("```")[1]
        if code.startswith("python"):
            code = code[len("python"):]

    return code.strip()


def explain_result(result_repr: str, question: str, max_tokens: int = 300) -> str:
    system = (
        "You are an expert who explains analytical results from health datasets "
        "clearly and safely. Provide short, helpful insights. Avoid medical diagnosis."
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"User Question: {question}\n\nResult: {result_repr}\n\nExplain the meaning."}
        ],
        max_tokens=max_tokens,
        temperature=0.2
    )

    return response.choices[0].message.content
