import re
import logging
import httpx

from src.agent.llm import OllamaClient
from src.agent.response_policy import GroundedResponsePolicy
from src.conversation.models import ConversationState
from src.conversation.state import (
    add_message,
    build_llm_messages,
)
from src.knowledge.retriever import CommunityKnowledgeRetriever
from src.conversation.extractor import DiscoveryExtractor
from src.agent.instructions import DISCOVERY_QUESTIONS
from src.conversation.discovery import record_discovery_response
from src.conversation.rule_extractor import extract_rules
from src.agent.booking_intent import BookingIntentDetector
from src.agent.contact_extractor import ContactDetailsExtractor
from datetime import datetime
from zoneinfo import ZoneInfo
from src.agent.booking_slot_selector import BookingSlotSelector
from src.agent.booking_confirmation_detector import (
    BookingConfirmationDetector,
    ConfirmationIntent,
)
from src.scheduling.models import BookingRequest

logger = logging.getLogger(__name__)

class ConversationEngine:
    """Coordinates conversation state, knowledge retrieval, and LLM responses."""

    def __init__(
        self,
        llm_client=None,
        knowledge_retriever=None,
        booking_available=False,
        response_policy=None,
        discovery_extractor=None,
        scheduling_service=None,
    ):
        self.llm = llm_client or OllamaClient()

        self.retriever = (
            knowledge_retriever
            or CommunityKnowledgeRetriever()
        )

        self.response_policy = (
            response_policy
            or GroundedResponsePolicy()
        )

        self.discovery_extractor = (
            discovery_extractor
            or DiscoveryExtractor(llm_client=self.llm)
        )

        self.scheduling_service = scheduling_service

        self.booking_available = (
            scheduling_service is not None
            and booking_available
        )

        self.booking_intent_detector = BookingIntentDetector()

        self.contact_extractor = ContactDetailsExtractor()

        self.booking_slot_selector = BookingSlotSelector()

        self.booking_confirmation_detector = BookingConfirmationDetector()

    def _booking_capability_message(self):
        """Return instructions describing the booking capability."""

        if self.booking_available:
            return (
                "Booking integration is configured. "
                "Only report an availability check or booking as successful "
                "after receiving a successful result from the actual "
                "booking integration."
            )

        return (
            "BOOKING CAPABILITY STATUS: UNAVAILABLE. "
            "No booking or availability integration is currently available. "
            "Do not claim to check availability, access a booking system, "
            "reserve a time, create an appointment, or complete a booking. "
            "Do not imply that any external booking action has occurred. "
            "Explain naturally that appointment availability cannot "
            "currently be verified."
        )

    def _contains_unsupported_booking_claim(
        self,
        response: str,
    ) -> bool:
        """Detect unsupported booking claims when booking is unavailable."""

        if self.booking_available:
            return False

        patterns = [
            r"\blet me check\b",
            r"\bchecking (?:our |the )?(?:availability|booking) system\b",
            r"\bI(?:'ll| will) check (?:our |the )?(?:availability|booking)\b",
            r"\bI(?:'ve| have) checked (?:our |the )?(?:availability|booking)\b",
            r"\bI(?:'ve| have) booked\b",
            r"\byour appointment is booked\b",
            r"\byou(?:'re| are) booked\b",
            r"\bappointment has been confirmed\b",
            r"\bI(?:'ll| will) book (?:that|you|an appointment)\b",
            r"\bI can book (?:that|you|an appointment)\b",
            r"\bavailable time slots\b",
        ]

        return any(
            re.search(pattern, response, re.IGNORECASE)
            for pattern in patterns
        )

    async def _extract_discovery_answers(
        self,
        state: ConversationState,
        caller_message: str,
        language: str = "en",
    ) -> None:
        """Combine rule-based and LLM extraction safely."""

        extracted_answers = {}

        try:
            rule_extraction = extract_rules(caller_message)

            for item in rule_extraction.answers:

                if item.certainty != "explicit":
                    continue

                if item.question not in DISCOVERY_QUESTIONS:
                    continue

                if item.evidence not in caller_message:
                    continue

                if (
                    item.question not in extracted_answers
                    or item.is_correction
                ):
                    extracted_answers[item.question] = item

        except Exception:
            logger.exception(
                "Rule-based discovery extraction failed."
            )

        try:
            llm_extraction = (
                await self.discovery_extractor.extract(
                    caller_message,
                    language=language,
                )
            )

            for item in llm_extraction.answers:

                if item.certainty != "explicit":
                    continue

                if item.question not in DISCOVERY_QUESTIONS:
                    continue

                if item.evidence not in caller_message:
                    continue

                extracted_answers[item.question] = item

        except Exception:
            logger.exception(
                "LLM discovery extraction failed."
            )

        for item in extracted_answers.values():

            existing_answer = (
                state.discovery_answers.get(
                    item.question
                )
            )

            if existing_answer and not item.is_correction:
                continue

            if not existing_answer and item.is_correction:
                continue

            record_discovery_response(
                state,
                item.question,
                item.answer,
            )

    async def respond(
        self,
        state: ConversationState,
        caller_message: str,
        language: str = "en",
    ) -> str:
        """Retrieve verified knowledge and generate a grounded response."""

        if not caller_message.strip():
            raise ValueError(
                "Caller message cannot be empty."
            )

        if state.status != "active":
            raise ValueError(
                "Conversation is not active."
            )

        caller_message = caller_message.strip()

        language_names = {
            "en": "English",
            "yo": "Yoruba",
            "ig": "Igbo",
            "ha": "Hausa",
        }

        language_name = language_names.get(
            language,
            "English",
        )

        add_message(
            state,
            "user",
            caller_message,
        )


        if state.booking.status == "awaiting_confirmation":

            intent = self.booking_confirmation_detector.detect(
                caller_message
            )

            if intent == ConfirmationIntent.UNCERTAIN:
                response = (
                    "Just to confirm, would you like me to book "
                    "this appointment? Please say yes or no."
                )

                add_message(state, "assistant", response)
                return response

            if intent == ConfirmationIntent.DECLINE:
                state.booking.status = "awaiting_selection"
                state.booking.selected_slot = None

                response = (
                    "No problem. Let's choose another appointment "
                    "time. Please select one of the available options."
                )

                add_message(state, "assistant", response)
                return response

            if intent == ConfirmationIntent.CONFIRM:

                try:
                    selected_slot = state.booking.selected_slot

                    if not selected_slot:
                        raise ValueError(
                            "No appointment slot has been selected."
                        )

                    preferred_start = datetime.fromisoformat(
                        selected_slot["start_time"]
                    )

                    lagos_timezone = ZoneInfo("Africa/Lagos")

                    if preferred_start.tzinfo is None:
                        preferred_start = preferred_start.replace(
                            tzinfo=lagos_timezone
                        )

                    request = BookingRequest(
                        first_name=state.booking.first_name,
                        last_name=state.booking.last_name,
                        email=state.booking.email,
                        phone=state.booking.phone,
                        appointment_type=state.booking.appointment_type,
                        preferred_start=preferred_start,
                        timezone="Africa/Lagos",
                    )

                    confirmation = (
                        await self.scheduling_service.create_booking(
                            request
                        )
                    )

                    state.booking.confirmation = (
                        confirmation.model_dump(mode="json")
                    )

                    state.booking.status = "confirmed"

                    confirmed_time = confirmation.start_time

                    if confirmed_time.tzinfo is None:
                        confirmed_time = confirmed_time.replace(
                            tzinfo=lagos_timezone
                        )

                    confirmed_time = confirmed_time.astimezone(
                        lagos_timezone
                    )

                    formatted_time = confirmed_time.strftime(
                        "%A, %B %d at %I:%M %p"
                    )

                    response = (
                        f"Your appointment has been successfully "
                        f"booked for {formatted_time}. "
                        f"A confirmation will be sent to "
                        f"{confirmation.invitee_email}. "
                        f"Your booking reference is "
                        f"{confirmation.booking_id}."
                    )

                    if confirmation.meeting_url:
                        response += (
                            f" Your Google Meet link is "
                            f"{confirmation.meeting_url}."
                        )
                    else:
                        response += (
                            " Your meeting details will be included "
                            "in the Calendly confirmation email."
                        )

                except Exception:
                    logger.exception(
                        "Appointment booking failed."
                    )

                    state.booking.status = "failed"
                    state.booking.error_message = (
                        "Appointment booking could not be completed."
                    )

                    response = (
                        "I'm sorry, but I couldn't complete your "
                        "appointment booking. Please try again later."
                    )

                add_message(state, "assistant", response)
                return response


        if state.booking.status == "awaiting_selection":

            selected_slot = (
                self.booking_slot_selector.select_slot(
                    caller_message,
                    state.booking.available_slots,
                )
            )

            if selected_slot is None:

                response = (
                    "I'm sorry, I couldn't match that selection "
                    "to one of the available appointment times. "
                    "Please choose a number from the list or "
                    "tell me the exact date and time."
                )

                add_message(
                    state,
                    "assistant",
                    response,
                )

                return response

            state.booking.selected_slot = selected_slot

            state.booking.status = "awaiting_confirmation"

            start_time = datetime.fromisoformat(
                selected_slot["start_time"]
            )

            lagos_timezone = ZoneInfo("Africa/Lagos")

            if start_time.tzinfo is None:
                start_time = start_time.replace(
                    tzinfo=lagos_timezone
                )

            start_time = start_time.astimezone(
                lagos_timezone
            )

            formatted_time = start_time.strftime(
                "%A, %B %d at %I:%M %p"
            )

            response = (
                f"You selected {formatted_time}. "
                "Would you like me to confirm this appointment?"
            )

            add_message(
                state,
                "assistant",
                response,
            )

            return response

        if state.booking.status == "collecting_details":

            extracted = (
                self.contact_extractor.extract(
                    caller_message
                )
            )

            if extracted.first_name:
                state.booking.first_name = (
                    extracted.first_name
                )

            if extracted.last_name:
                state.booking.last_name = (
                    extracted.last_name
                )

            if extracted.email:
                state.booking.email = (
                    extracted.email
                )

            if extracted.phone:
                state.booking.phone = (
                    extracted.phone
                )

            missing_details = []

            if not state.booking.first_name:
                missing_details.append(
                    "first name"
                )

            if not state.booking.last_name:
                missing_details.append(
                    "last name"
                )

            if not state.booking.email:
                missing_details.append(
                    "email address"
                )

            if missing_details:

                if len(missing_details) == 1:

                    response = (
                        "Thank you. I just need your "
                        f"{missing_details[0]} "
                        "to continue."
                    )

                else:

                    missing_text = ", ".join(
                        missing_details[:-1]
                    )

                    missing_text += (
                        f" and {missing_details[-1]}"
                    )

                    response = (
                        "Thank you. I still need your "
                        f"{missing_text} "
                        "to continue."
                    )

                add_message(
                    state,
                    "assistant",
                    response,
                )

                return response

            state.booking.status = "awaiting_availability"

            response = (
                f"Thank you, {state.booking.first_name}. "
                "I have your contact details. "
                "Let me check the available appointment times."
            )

            add_message(
                state,
                "assistant",
                response,
            )

            try:
                lagos_timezone = ZoneInfo("Africa/Lagos")

                today = datetime.now(lagos_timezone).date()

                available_slots = await self.scheduling_service.get_availability(
                    start_date=today,
                    days=7,
                    timezone_name="Africa/Lagos",
                )

                if not available_slots:
                    state.booking.status = "failed"
                    state.booking.error_message = (
                        "No available appointment slots were returned."
                    )

                    response = (
                        "I'm sorry, but I couldn't find any available "
                        "appointment times over the next seven days. "
                        "Would you like to try another date?"
                    )

                    add_message(
                        state,
                        "assistant",
                        response,
                    )

                    return response

                offered_slots = available_slots[:5]

                state.booking.available_slots = [
                    slot.model_dump(mode="json")
                    for slot in offered_slots
                ]

                state.booking.status = "awaiting_selection"

                slot_messages = []

                for index, slot in enumerate(offered_slots, start=1):
                    start_time = slot.start_time

                    if start_time.tzinfo is None:
                        start_time = start_time.replace(
                            tzinfo=lagos_timezone
                        )

                    start_time = start_time.astimezone(lagos_timezone)

                    formatted_time = start_time.strftime(
                        "%A, %B %d at %I:%M %p"
                    )

                    slot_messages.append(
                        f"{index}. {formatted_time}"
                    )

                slots_text = "\n".join(slot_messages)

                response = (
                    "Here are the first available appointment times "
                    "over the next seven days:\n\n"
                    f"{slots_text}\n\n"
                    "Which time would work best for you?"
                )

                add_message(state, "assistant", response)
                return response

            except Exception as exc:
                logger.exception(
                    "Failed to retrieve appointment availability."
                )

                state.booking.status = "failed"
                state.booking.error_message = str(exc)

                response = (
                    "I'm sorry, but I'm having trouble checking "
                    "appointment availability right now. "
                    "Please try again shortly."
                )

                add_message(state, "assistant", response)
                return response

        booking_intent = (
            self.booking_intent_detector.detect(
                caller_message
            )
        )

        if booking_intent.detected:

            if not self.booking_available:

                response = (
                    "I'd be happy to help arrange an appointment. "
                    "However, our appointment booking system is not "
                    "currently available, so I cannot currently verify "
                    "available appointment times or confirm a booking. "
                    "Please contact the community team directly "
                    "for assistance with scheduling."
                )

                add_message(
                    state,
                    "assistant",
                    response,
                )

                return response

            state.booking.status = (
                "collecting_details"
            )

            state.booking.appointment_type = (
                booking_intent.appointment_type
            )

            response = (
                "I'd be happy to help arrange that for you. "
                "Before we check available appointment times, "
                "could I have your first and last name "
                "and email address?"
            )

            add_message(
                state,
                "assistant",
                response,
            )

            return response

        retrieval_result = (
            self.retriever.retrieve(
                caller_message
            )
        )

        evidence = retrieval_result["evidence"]

        policy_response = (
            self.response_policy.generate(
                caller_message,
                evidence,
            )
        )

        if policy_response is not None:

            await self._extract_discovery_answers(
                state,
                caller_message,
                language=language,
            )

            add_message(
                state,
                "assistant",
                policy_response,
            )

            return policy_response

        messages = build_llm_messages(
            state,
            knowledge_evidence=evidence,
        )

        messages.insert(
            1,
            {
                "role": "system",
                "content": (
                    self._booking_capability_message()
                ),
            },
        )

        messages.insert(
            2,
            {
                "role": "system",
                "content": (
                    "RESPONSE GROUNDING AND CONCISENESS: "
                    "For factual questions about WillowBrook, use only the "
                    "provided evidence. If the evidence does not confirm an "
                    "answer, say so briefly in one or two sentences. "
                    "Do not invent facts, services, prices, capabilities, "
                    "or real-time information. When appropriate, offer to "
                    "arrange a conversation with the community team. "
                    "For ordinary conversational questions, respond naturally. "
                    "Avoid unnecessary explanations, repeated disclaimers, "
                    "and unrelated suggestions. "
                    f"LANGUAGE REQUIREMENT: Respond in {language_name}. "
                    "Use natural, fluent language and preserve the caller's meaning. "
                    "Do not switch to English unless the caller does."
                ),
            },
        )

        try:

            response = await self.llm.chat(
                messages
            )

        except (
            httpx.HTTPError,
            RuntimeError,
        ):

            logger.exception(
                "Main conversation LLM failed. "
                "Using safe fallback."
            )

            response = (
                "I'm sorry, I'm having trouble accessing our "
                "information system right now. I don't want to give "
                "you unconfirmed information. Please contact the "
                "community team for assistance."
            )

        else:

            await self._extract_discovery_answers(
                state,
                caller_message,
                language=language,
            )

        if (
            self._contains_unsupported_booking_claim(
                response
            )
        ):

            response = (
                "I can explain our appointment process, but I cannot "
                "currently verify available appointment times or complete "
                "a booking. I don't want to give you unconfirmed information."
            )

        add_message(
            state,
            "assistant",
            response,
        )

        return response