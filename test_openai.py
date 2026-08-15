from app.ai.openai_client import client


response = client.responses.create(
    model="gpt-4.1-mini",
    input="Say hello to my AI Sales Assistant in one sentence."
)

print(response.output_text)