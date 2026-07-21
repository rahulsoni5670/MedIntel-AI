"""
app/services/llm_service.py
---------------------------------
LLM service responsible for generating grounded answers
using Groq.
"""

from __future__ import annotations

import logging

from groq import Groq

from app.core.config import Settings

logger = logging.getLogger(__name__)


class LLMService:
    """Service responsible for interacting with the Groq LLM."""

    def __init__(self, settings: Settings):
        self.settings = settings

        # -----------------------------
        # Debug configuration
        # -----------------------------
        print("=" * 60)
        print("Initializing Groq Client...")
        print("Groq API Key :", repr(settings.groq_api_key))
        print("Groq Model   :", repr(settings.groq_model))
        print("=" * 60)

        # -----------------------------
        # Validate API key
        # -----------------------------
        if not settings.groq_api_key or not settings.groq_api_key.strip():
            raise ValueError(
                "GROQ_API_KEY is missing. Please add it to backend/.env"
            )

        # -----------------------------
        # Initialize Groq client
        # -----------------------------
        self.client = Groq(
            api_key=settings.groq_api_key.strip()
        )

        logger.info(
            "Groq client initialized using model '%s'",
            settings.groq_model,
        )

    def _build_prompt(
        self,
        question: str,
        context: str,
    ) -> str:
        """
        Build a grounded RAG prompt.
        """

        return f"""
You are MedIntel AI, a medical research assistant.

Use ONLY the retrieved context below to answer the question.

If the answer is not contained in the retrieved context, reply exactly:

"I couldn't find this information in the uploaded documents."

------------------------
Retrieved Context
------------------------

{context}

------------------------
Question
------------------------

{question}

------------------------
Answer
------------------------
"""

    def generate_answer(
        self,
        question: str,
        context: str,
    ) -> str:
        """
        Generate an answer using Groq.
        """

        prompt = self._build_prompt(
            question=question,
            context=context,
        )

        try:
            response = self.client.chat.completions.create(
                model=self.settings.groq_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are MedIntel AI. "
                            "Answer ONLY from the retrieved document context."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=self.settings.llm_temperature,
                max_tokens=self.settings.llm_max_tokens,
            )

            answer = response.choices[0].message.content

            if not answer:
                return "I couldn't generate an answer."

            return answer.strip()

        except Exception as exc:
            logger.exception("Groq API failed")

            raise RuntimeError(
                f"Failed to generate answer: {exc}"
            ) from exc