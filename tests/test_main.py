from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.main import app, build_openai_input, extract_text_from_pdf


client = TestClient(app)


def test_build_openai_input_keeps_prompt_and_appends_text():
    result = build_openai_input("Sample extracted text")

    assert "You are an elite English learning specialist" in result
    assert "Return ONLY raw CSV text." in result
    assert result.endswith("\n\nSample extracted text")


def test_extract_text_from_empty_pdf_bytes_returns_bad_request():
    response = client.post(
        "/process-pdf",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.text == "Uploaded PDF is empty."


def test_process_pdf_returns_csv_text():
    fake_response = Mock(output_text="take stock\tType: idiom | Meaning: review a situation | Example: We took stock after the launch. | Level: C1 | Freq: medium | Context: business")

    with patch("app.main.extract_text_from_pdf", return_value="Extracted PDF text"):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            with patch("app.main.OpenAI") as openai_cls:
                openai_cls.return_value.responses.create.return_value = fake_response

                response = client.post(
                    "/process-pdf",
                    files={"file": ("sample.pdf", b"%PDF fake", "application/pdf")},
                )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.text.startswith("take stock\tType: idiom")
    openai_cls.return_value.responses.create.assert_called_once()


def test_extract_text_from_invalid_pdf_raises_bad_request():
    try:
        extract_text_from_pdf(b"not a pdf")
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
        assert getattr(exc, "detail", None) == "Invalid PDF file."
    else:
        raise AssertionError("Expected invalid PDF to raise an HTTPException")


def test_missing_openai_api_key_returns_plain_text_error():
    with patch("app.main.extract_text_from_pdf", return_value="Extracted PDF text"):
        with patch.dict("os.environ", {}, clear=True):
            response = client.post(
                "/process-pdf",
                files={"file": ("sample.pdf", b"%PDF fake", "application/pdf")},
            )

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "OPENAI_API_KEY is not configured."
