from src.llm import chat_with_ai

messages = [
    {
        "role": "user",
        "content": "I want a cute and affordable date in Charlotte under $50."
    }
]

response = chat_with_ai(messages)

print("\nExploreUSA AI says:\n")
print(response)