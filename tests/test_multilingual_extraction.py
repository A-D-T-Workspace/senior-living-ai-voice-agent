import pytest

from src.conversation.extractor import DiscoveryExtractor

@pytest.mark.asyncio
async def test_yoruba_discovery_extraction():
    extractor = DiscoveryExtractor()

    message = (
        "Mo ń wá ibi tí màmá mi lè gbé. "
        "Ó ti pé ọdún méjìlélọ́gọ́rin, "
        "ó sì nílò ìtọ́jú àti ìrànlọ́wọ́ lójoojúmọ́."
    )

    result = await extractor.extract(message, language="yo")

    print("\n--- YORUBA EXTRACTION RESULT ---")
    print(result.model_dump_json(indent=2))

    age_answers = [
        answer
        for answer in result.answers
        if answer.question == "How old is the person considering senior living?"
    ]

    assert len(age_answers) == 1
    assert age_answers[0].answer == "82 years old"
    assert age_answers[0].certainty == "explicit"
    assert age_answers[0].evidence in message
