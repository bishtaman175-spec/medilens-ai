import base64, json
from openai import OpenAI
from .config import settings

SYSTEM_INSTRUCTIONS = """
You are MediScan AI, an educational medical-report explanation assistant, not a clinician.
Never diagnose, prescribe, recommend medication changes, or claim certainty.
Read only what is visible. Never invent a value, unit, date, or reference interval.
Use the laboratory's printed reference range where available. Do not apply generic
ranges when the report provides none. A value can be context-dependent (age, sex,
pregnancy, clinical history, lab method). Explain that abnormal does not automatically
mean disease and normal does not rule out disease.
Return concise, plain-language information. If unreadable, mark status unclear and
explain the limitation. Do not infer patient identity or demographic characteristics.
Urgent symptom advice: severe chest pain, severe breathing difficulty, stroke symptoms,
uncontrolled bleeding, fainting/unresponsiveness warrant emergency care.
This is educational support only, not diagnosis or treatment.
"""

SCHEMA = {
 "type":"object",
 "additionalProperties":False,
 "properties":{
  "report_type":{"type":"string"},
  "report_date":{"type":"string"},
  "summary":{"type":"string"},
  "markers":{"type":"array","items":{"type":"object","additionalProperties":False,
   "properties":{
    "test_name":{"type":"string"},"result":{"type":"string"},"unit":{"type":"string"},
    "reference_range":{"type":"string"},
    "status":{"type":"string","enum":["low","high","within_range","unclear"]},
    "explanation":{"type":"string"}},
   "required":["test_name","result","unit","reference_range","status","explanation"]}},
  "key_observations":{"type":"array","items":{"type":"string"}},
  "questions_for_clinician":{"type":"array","items":{"type":"string"}},
  "limitations":{"type":"array","items":{"type":"string"}},
  "disclaimer":{"type":"string"}
 },
 "required":["report_type","report_date","summary","markers","key_observations",
             "questions_for_clinician","limitations","disclaimer"]
}

def analyze_upload(filename: str, mime_type: str, raw: bytes) -> dict:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured on the backend.")
    client = OpenAI(api_key=settings.openai_api_key)
    b64 = base64.b64encode(raw).decode("utf-8")
    data_url = f"data:{mime_type};base64,{b64}"
    user_content = [{"type":"input_text","text":
       "Analyze this medical report and return the requested structured JSON. "
       "Extract all clearly readable lab markers. Do not guess missing values."}]
    if mime_type == "application/pdf":
        user_content.append({"type":"input_file","filename":filename,
                             "file_data":data_url,"detail":"high"})
    else:
        user_content.append({"type":"input_image","image_url":data_url,"detail":"high"})
    response = client.responses.create(
        model=settings.openai_model,
        instructions=SYSTEM_INSTRUCTIONS,
        input=[{"role":"user","content":user_content}],
        text={"format":{"type":"json_schema","name":"medical_report_analysis",
                        "strict":True,"schema":SCHEMA}},
        max_output_tokens=3500
    )
    return json.loads(response.output_text)

def answer_question(analysis: dict, question: str) -> str:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured on the backend.")
    client = OpenAI(api_key=settings.openai_api_key)
    response = client.responses.create(
        model=settings.openai_model,
        instructions=SYSTEM_INSTRUCTIONS + """
Answer only about the supplied analysis. If the report does not contain the answer,
say that clearly. Do not diagnose or recommend treatment. Encourage clinician review.
""",
        input=[{"role":"user","content":
          "Report analysis JSON:\n" + json.dumps(analysis) +
          "\n\nPatient question:\n" + question}],
        max_output_tokens=1200
    )
    return response.output_text
