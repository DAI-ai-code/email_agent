import os
from groq import Groq

class GroqClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.client = Groq(api_key=self.api_key)

    def analyze_content(self, text, prompt):
        """
        Analyzes the provided text using the Groq API with a specific prompt.
        """
        try:
            completion = self.client.chat.completions.create(
                model="llama3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a helpful AI assistant that analyzes email attachments and content."},
                    {"role": "user", "content": f"{prompt}\n\nContent:\n{text[:15000]}"} # Truncate to avoid context limit issues for now
                ],
                temperature=0.5,
                max_tokens=1024,
                top_p=1,
                stream=False,
                stop=None,
            )
            return completion.choices[0].message.content
        except Exception as e:
            return f"Error calling Groq API: {e}"

    def chat(self, messages):
        """
        General chat method for Q&A.
        messages: list of dicts [{"role": "user", "content": "..."}]
        """
        try:
             completion = self.client.chat.completions.create(
                model="llama3-8b-8192",
                messages=messages,
                temperature=0.7,
                max_tokens=1024,
                top_p=1,
                stream=False,
                stop=None,
            )
             return completion.choices[0].message.content
        except Exception as e:
            return f"Error in chat: {e}"
