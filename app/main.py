import io
import os

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import PlainTextResponse, Response
from openai import OpenAI
from openai import APIError, APIStatusError, APITimeoutError
from pypdf import PdfReader


REQUIRED_PROMPT = """You are an elite English learning specialist focused on advanced vocabulary (C1–C2), collocations, idioms, and phrasal verbs.

Your task is to extract and transform the provided text into high-quality learning entries suitable for advanced learners.

INSTRUCTIONS:

1. Identify and extract:

* Advanced collocations
* Idioms
* Phrasal verbs
* Key expressions relevant for C1-C2 learners

2. For EACH item, provide:

* Expression
* Type (collocation, idiom, phrasal verb, expression)
* Meaning (clear, precise, natural English)
* Example (natural, contextualized sentence)
* Level (CEFR: B2, C1, or C2)
* Frequency (low, medium, high)
* Context (business, academic, daily, formal, informal)

3. STRICT CLASSIFICATION RULES (CRITICAL):
   You MUST simulate Cambridge Dictionary classification:

* Collocation = natural word combinations
* Idiom = figurative meaning
* Phrasal verb = verb + particle

NEVER mix types. Choose ONLY ONE.

4. SELF-CHECK BEFORE OUTPUT:

* Figurative? → idiom
* Verb + particle? → phrasal verb
* Otherwise → collocation
  If unsure -> collocation

5. QUALITY CONTROL:

* Do NOT invent wrong classifications
* Prefer precision over quantity
* Reduce items if needed to keep accuracy high

6. OUTPUT FORMAT (STRICT):
   expression<TAB>Type: ... | Meaning: ... | Example: ... | Level: ... | Freq: ... | Context: ...

RULES:

* Use REAL TAB between fields
* One entry per line
* No quotes
* No JSON
* No markdown
* No code blocks

7. MANDATORY:
   Return ONLY raw CSV text.
   Do not explain anything.
   Do not add comments.
   Do not add headers."""


app = FastAPI(title="pdf-to-flashcards")


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> PlainTextResponse:
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid PDF file.") from exc

    text = "\n".join(page.strip() for page in pages_text if page.strip()).strip()
    if not text:
        raise HTTPException(status_code=400, detail="PDF has no extractable text.")

    return text


def build_openai_input(text: str) -> str:
    return f"{REQUIRED_PROMPT}\n\n{text}"


def call_openai(prompt_with_text: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured.")

    client = OpenAI(api_key=api_key)

    try:
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=prompt_with_text,
        )
    except (APIError, APIStatusError, APITimeoutError) as exc:
        raise HTTPException(status_code=502, detail="OpenAI API error.") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Unexpected OpenAI error.") from exc

    csv_text = response.output_text.strip()
    if not csv_text:
        raise HTTPException(status_code=502, detail="OpenAI returned an empty response.")

    return csv_text


@app.post("/process-pdf")
async def process_pdf(file: UploadFile = File(...)) -> Response:
    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")

    extracted_text = extract_text_from_pdf(pdf_bytes)
    prompt_with_text = build_openai_input(extracted_text)
    csv_text = call_openai(prompt_with_text)

    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="flashcards.csv"'},
    )
