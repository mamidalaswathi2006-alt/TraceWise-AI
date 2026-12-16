
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=60000)
)

try:
    start = time.perf_counter()

    print("Testing Gemini 3.5 Flash-Lite...")

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Reply with only: TraceWise connection successful."
    )

    print("Response:", response.text)
    print("Time:", round(time.perf_counter() - start, 2), "seconds")

except Exception as error:
    print("Test failed:", repr(error))

finally:
    client.close()
