import json
import unicodedata

from pydantic import ValidationError

from src.agent.llm import OllamaClient
from src.agent.instructions import DISCOVERY_QUESTIONS
from src.conversation.age_parser import extract_age
from src.conversation.extraction import (
    DiscoveryExtraction,
    ExtractedDiscoveryAnswer,
)
from src.config import get_settings

class DiscoveryExtractor:
    """Extract structured discovery answers using an LLM."""

    def __init__(self, llm_client=None):
        settings = get_settings()
        self.llm = llm_client or OllamaClient(
            model=settings.multilingual_ollama_model,
            num_predict=600,
        )
    
    @staticmethod
    def normalize_question(question: str) -> str | None:
        """Map equivalent LLM question wording to canonical questions."""

        aliases = {
            "what is the age of the person considering senior living?":
                "How old is the person considering senior living?",

            "what is the person's age?":
                "How old is the person considering senior living?",
        }

        normalized = " ".join(question.casefold().split())

        for canonical in DISCOVERY_QUESTIONS:
            if normalized == " ".join(canonical.casefold().split()):
                return canonical

        return aliases.get(normalized)

    async def extract(
        self,
        caller_message: str,
        language: str = "en",
    ) -> DiscoveryExtraction:
        """Extract and validate discovery answers from caller input."""

        if not caller_message.strip():
            raise ValueError("Caller message cannot be empty.")

        
        language_names = {
            "en": "English",
            "yo": "Yoruba",
            "ig": "Igbo",
            "ha": "Hausa",
        }

        language_name = language_names.get(language, "English")

        system_prompt = (
            "You are a structured multilingual information extraction system.\n"
            f"The caller is speaking {language_name}.\n"
            "Understand the caller's original language, including natural "
            "expressions and conversational wording.\n"
            "Extract only information explicitly provided by the caller.\n"
            "Do not invent, assume, or infer unsupported answers.\n\n"

            "LANGUAGE HANDLING:\n"
            "1. Understand the caller's message in its original language.\n"
            "2. Write extracted answer values in clear, natural English "
            "so they can be stored consistently in the discovery database.\n"
            "3. Evidence must remain in the caller's original language.\n"
            "4. Copy evidence character-for-character from the original "
            "caller message. Never translate or paraphrase evidence.\n"
            "5. Do not mistake a question, expression of uncertainty, "
            "or conversational statement for a confirmed answer.\n\n"

            "Return valid JSON with this exact structure:\n"
            '{"answers": [{"question": "...", "answer": "...", '
            '"evidence": "...", "certainty": "explicit", '
            '"is_correction": false}]}\n\n'

            "Rules:\n"
            "1. Use only the supplied discovery questions.\n"
            "2. Extract EVERY distinct answer explicitly supported by the caller.\n"
            "3. Never stop after extracting just one answer when more are available.\n"
            "4. One caller message may contain answers to several questions.\n"
            "5. Map each fact to its most appropriate discovery question.\n"
            "6. Evidence is a literal quotation, not a translation. "
            "Copy it directly from the caller's message.\n"
            "7. Preserve every original character, including accents, "
            "diacritics, tone marks, and punctuation.\n"
            "8. Never remove or replace diacritics when copying evidence.\n"
            "9. If you cannot reproduce an exact evidence substring, "
            "do not extract that answer.\n"
            "10. All extracted answer values must be written in English, "
            "even when the caller speaks another language.\n"

            "FACT-TO-QUESTION MAPPING:\n"
            "- A person's age belongs to the age question.\n"
            "- This applies even when age is mentioned alongside "
            "care needs or other motivations.\n"
            "- Yoruba expressions containing 'ọdún' followed by "
            "an age value indicate the person's age.\n"
            "- For example, 'Ó ti pé ọdún méjìlélọ́gọ́rin' "
            "means the person is 82 years old.\n"
            "- Where the person currently lives belongs to the current "
            "living situation question.\n"
            "- A person seeking a place for a relative does not "
            "automatically establish a specific living arrangement.\n"
            "- A private suite or shared suite being considered belongs "
            "to the living arrangement question.\n"
            "- Reasons for considering senior living belong to the "
            "motivation question.\n"
            "- Daily care and assistance needs can be recorded as "
            "motivation when no separate care-needs question exists.\n"
            "- Do not combine age and care needs into one answer.\n"
            "- Do not combine different facts into one answer.\n"
            "- Every evidence value must be copied character-for-character "
            "from the caller message.\n"
            "- Never invent, reconstruct, or paraphrase evidence.\n"

            + "\n".join(
                f"- {question}"
                for question in DISCOVERY_QUESTIONS
            )
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": caller_message,
            },
        ]

        response = await self.llm.chat(
            messages,
            response_format="json",
        )

        print("\n--- RAW LLM EXTRACTION RESPONSE ---")
        print(response)

        try:
            data = json.loads(response)
            extraction = DiscoveryExtraction.model_validate(data)

        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(
                "LLM returned an invalid discovery extraction."
            ) from exc

        validated_answers = []

        placeholders = {
            "not specified",
            "unknown",
            "not provided",
            "n/a",
            "none",
        }

        age_question = (
            "How old is the person considering senior living?"
        )

        original_message = unicodedata.normalize(
            "NFC", caller_message
        )

        for answer in extraction.answers:
            canonical_question = self.normalize_question(
                answer.question
            )

            if canonical_question is None:
                continue

            if canonical_question == age_question:
                continue

            if answer.answer.strip().casefold() in placeholders:
                continue

            original_evidence = unicodedata.normalize(
                "NFC", answer.evidence
            )

            if original_evidence not in original_message:
                continue

            validated_answers.append(
                answer.model_copy(
                    update={
                        "question": canonical_question,
                        "answer": answer.answer.strip(),
                    }
                )
            )

        parsed_age = extract_age(
            caller_message,
            language=language,
        )

        if parsed_age is not None and age_question in DISCOVERY_QUESTIONS:
            validated_answers.append(
                ExtractedDiscoveryAnswer(
                    question=age_question,
                    answer=f"{parsed_age.age} years old",
                    evidence=parsed_age.evidence,
                    certainty="explicit",
                    is_correction=parsed_age.is_correction,
                )
            )

        return DiscoveryExtraction(answers=validated_answers)
