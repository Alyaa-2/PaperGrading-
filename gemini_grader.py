import os
import time
from google import genai
from google.genai.errors import ServerError

def evaluate_paper(uploaded_file, rubric_text: str) -> tuple[str, str]:
    """
    Sends the raw student paper file (PDF/image/doc) and grading rubric directly 
    to Gemini to evaluate, leveraging Gemini's native multimodal capabilities.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "Error", "Gemini API key not found in environment variables. Please set GEMINI_API_KEY."

    client = genai.Client(api_key=api_key)
    
    prompt = f"""
You are an expert academic evaluator and professor. Please evaluate the following student paper (which may be a scanned or handwritten document) based strictly on the provided grading rubric.

---
### GRADING RUBRIC:
{rubric_text}
---

Provide your evaluation in the following structure:
1. **Final Grade:** (e.g., A, B+, 85/100, etc.)
2. **Evaluation Summary:** A detailed breakdown explaining strengths, weaknesses, and how points were awarded or docked based on the rubric criteria.
"""

    max_retries = 3
    delay = 3  # seconds between retries

    for attempt in range(max_retries):
        try:
            # Read the raw bytes from the uploaded file stream
            file_bytes = uploaded_file.getvalue()
            file_name = uploaded_file.name
            file_ext = file_name.split(".")[-1].lower()

            # Map extension to correct mime type for Gemini
            mime_map = {
                "pdf": "application/pdf",
                "png": "image/png",
                "jpg": "image/jpeg",
                "jpeg": "image/jpeg",
                "txt": "text/plain"
            }
            mime_type = mime_map.get(file_ext, "application/pdf")

            response = client.models.generate_content(
                model="gemini-3.8-flash",  # Using a fast multimodal model version
                contents=[
                    prompt,
                    {
                        "inline_data": {
                            "data": file_bytes,
                            "mime_type": mime_type
                        }
                    }
                ],
            )
            
            output_text = response.text
            
            grade = "Evaluated"
            summary = output_text
            
            if "Final Grade:" in output_text:
                parts = output_text.split("Evaluation Summary:")
                if len(parts) == 2:
                    grade = parts[0].replace("Final Grade:", "").strip()
                    summary = parts[1].strip()

            return grade, summary

        except ServerError as se:
            if attempt < max_retries - 1:
                time.sleep(delay)
                continue
            return "Error", f"Gemini servers are experiencing high demand (503). Please try again in a moment: {se}"
        except Exception as e:
            return "Error", f"Failed to communicate with Gemini API: {e}"

    return "Error", "Maximum retry attempts reached due to server congestion."