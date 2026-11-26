# SeniorLiving AI — Intelligent Voice Sales & Appointment Booking Agent

An AI-powered voice-agent prototype for senior living enquiries, prospective resident discovery, lead qualification, and simulated appointment booking.

**Project Status:** Functional portfolio prototype. English voice conversations have been tested end to end. The application includes a modular voice architecture, local LLM integration, knowledge-grounded responses, structured lead discovery, conversation persistence, and a simulated appointment booking workflow.

---

## 1. Project Overview

SeniorLiving AI is an AI engineering project exploring how conversational AI and real-time voice technology can improve how senior living communities handle prospective resident enquiries.

The system is designed to:

- Engage callers through natural voice conversations.
- Understand prospective residents' and family members' needs.
- Answer questions using available community information.
- Collect and structure relevant lead details.
- Maintain context across multiple conversation turns.
- Identify appointment and community-tour requests.
- Present available appointment slots through a simulated scheduling workflow.
- Process booking confirmations, declines, and uncertain responses.

The demonstration uses **WillowBrook Senior Living**, a fictional senior living community created for this project.

The project demonstrates how speech recognition, local language models, speech synthesis, conversation management, knowledge retrieval, structured extraction, and scheduling logic can work together in an integrated AI application.

This is an independent AI engineering portfolio project.

## 2. Problem Statement

Senior living communities receive enquiries from prospective residents and family members who need information about accommodation, facilities, services, care arrangements, pricing, and community visits.

Traditional enquiry handling can involve:

- Repetitive questions from prospective residents and families.
- Delays in responding to enquiries.
- Inconsistent information across conversations.
- Manual collection of prospective resident information.
- Difficulty maintaining context across multiple interactions.
- Manual coordination of appointment requests.

SeniorLiving AI explores an AI-powered approach to these challenges through a conversational voice interface.

The agent is intended to serve as an accessible first point of contact while directing sensitive, complex, or unconfirmed matters to the appropriate human team.

## 3. Core Capabilities

### Conversational AI and voice processing

- LiveKit-based voice-agent orchestration.
- Faster-Whisper speech recognition.
- Llama 3.2 3B local language-model inference through Ollama.
- Piper text-to-speech.
- Context-aware, multi-turn conversation management.
- Language-aware response instructions.
- Graceful handling of selected language-model failures.

### Knowledge-grounded responses

- Retrieval of relevant community information.
- Responses guided by available community evidence.
- Restrictions against unsupported claims about facilities, services, care capabilities, and pricing.
- Appropriate handling of questions where verified information is unavailable.

### Lead discovery and information extraction

- Structured discovery questions.
- Extraction of prospective resident information.
- Age parsing and validation.
- Contact information extraction.
- Recognition of caller intent.
- Support for corrections to previously supplied information.
- Conversation-state management and persistence.

### Appointment booking workflow

The project includes an implemented appointment booking workflow using a mock scheduling provider.

The workflow supports:

1. Detection of appointment or community-tour intent.
2. Collection of required contact details.
3. Retrieval of simulated available appointment slots.
4. Selection of an available slot.
5. Presentation of booking details for confirmation.
6. Recognition of confirmation, decline, or uncertain responses.
7. Creation of a simulated booking when the caller confirms.
8. Storage of the resulting booking confirmation and workflow status.

**Integration limitation:** The current scheduling provider is a mock implementation. It demonstrates booking orchestration and confirmation logic but does not establish live Calendly availability or real external appointment creation.

### Conversation persistence

- SQLite-based storage.
- Persistent conversation state.
- Preservation of conversation history.
- Storage of booking workflow information.

### Multilingual development

Initial language targets:

- English
- Yoruba
- Igbo
- Hausa

Language-aware processing and extraction have been developed and tested. However, complete multilingual spoken conversations have not been validated. English remains the verified end-to-end spoken experience.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend API | FastAPI |
| Voice orchestration | LiveKit Agents |
| Speech recognition | Faster-Whisper |
| Language model | Llama 3.2 3B |
| Local inference runtime | Ollama |
| Text-to-speech | Piper TTS |
| Database | SQLite |
| Testing | pytest |
| Version control | Git and GitHub |

### Why a local AI stack?

The project prioritises locally runnable and cost-conscious AI components where practical.

Ollama enables the language model to run locally rather than requiring every inference request to be sent to a hosted LLM API.

This approach supports experimentation, cost control, and practical understanding of self-hosted AI systems.

Local inference does not automatically guarantee privacy or production security. Those require additional engineering controls.

## 5. System Architecture

The application is organised into modular components.

| Component | Responsibility |
|---|---|
| `src/agent/` | Conversation orchestration, LLM integration, and agent behaviour |
| `src/api/` | FastAPI application and API endpoints |
| `src/conversation/` | Conversation state, extraction, and dialogue functionality |
| `src/voice/` | Speech recognition, speech synthesis, and voice adapters |
| `src/knowledge/` | Community knowledge and grounded information |
| `src/scheduling/` | Appointment workflow and scheduling provider |
| `src/crm/` | Lead and CRM-related functionality |
| `src/evaluation/` | Evaluation and quality-testing functionality |

### Voice conversation flow

1. A caller joins a LiveKit voice session.
2. The voice agent receives caller audio.
3. Faster-Whisper converts speech into text and provides detected-language metadata.
4. The conversation engine processes the message and available conversation context.
5. Relevant community information is retrieved where applicable.
6. The local language model generates a response subject to system instructions and grounding rules.
7. Piper generates spoken audio.
8. The voice agent returns the response to the caller.
9. Conversation information can be persisted through the application's storage layer.

### Appointment booking flow

1. The caller expresses an intention to arrange a visit or consultation.
2. The system identifies the booking intent and appointment type.
3. Required contact information is collected.
4. The scheduling service retrieves simulated available slots.
5. The caller selects a slot.
6. The agent requests explicit confirmation.
7. The confirmation detector identifies whether the caller confirms, declines, or is uncertain.
8. A simulated booking is created when confirmation is received.
9. The booking confirmation is saved in the conversation workflow state.

## 6. Multilingual Development

The project has begun implementing language-aware conversation handling for English, Yoruba, Igbo, and Hausa.

The speech-recognition pipeline preserves detected-language metadata, while the conversation layer can pass supported language information into response instructions.

**Important limitation:** Language-aware processing and extraction tests do not establish complete multilingual voice capability.

The verified end-to-end spoken experience is English. Yoruba, Igbo, and Hausa recognition and response prompting remain experimental and require representative native-speaker testing.

The current Piper voice configuration is English-language. Multilingual speech synthesis has not been verified.

## 7. Installation and Setup

### Prerequisites

- Python 3.12
- Git
- [Ollama](https://ollama.com/)
- [LiveKit Cloud](https://cloud.livekit.io/) account and project credentials
- LiveKit CLI
- A local copy of this repository

### Clone the repository

```powershell
git clone https://github.com/A-D-T-Workspace/senior-living-ai-voice-agent.git

cd senior-living-ai-voice-agent
```

### Create and activate a virtual environment

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1
```

### Install core dependencies

```powershell
pip install -r requirements.txt
```

### Install voice and LiveKit dependencies

```powershell
pip install livekit==1.1.21 livekit-agents==1.8.10 livekit-api==1.2.2 livekit-plugins-silero==1.8.10 faster-whisper==1.2.1 piper-tts==1.8.0
```

### Configure Ollama

Install and start Ollama, then download the configured model:

```powershell
ollama pull llama3.2:3b
```

Confirm that the model is available:

```powershell
ollama list
```

### Configure the Piper voice model

The project uses the Piper English voice model:

```text
models/piper/en_US-lessac-medium.onnx
```

Configuration:

```env
PIPER_VOICE=models/piper/en_US-lessac-medium.onnx
```

The corresponding ONNX model and configuration file are included in the project.

### Configure environment variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the required settings in `.env`.

**Application and security**
- `APP_NAME`
- `APP_ENV`
- `DEBUG`
- `SECRET_KEY`

**Local LLM**
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`

**Voice processing**
- `WHISPER_MODEL`
- `PIPER_VOICE`

**Database**
- `DATABASE_URL`

**LiveKit**
- `LIVEKIT_URL`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`

**Optional integrations**
- `CALENDLY_ACCESS_TOKEN`
- `CALENDLY_EVENT_TYPE_URI`
- `GOOGLE_SHEETS_ID`
- `GOOGLE_SERVICE_ACCOUNT_FILE`

Calendly and Google Sheets variables are configuration placeholders. Their live integrations have not been validated.

Never commit `.env` files, API keys, access tokens, or other secrets to GitHub.

## 8. Running the Application

The API and voice worker run in separate terminals.

### Terminal 1 — Start the API

```powershell
uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

### Terminal 2 — Start the LiveKit worker

```powershell
python -m src.agent.worker dev
```

The worker should connect to the configured LiveKit environment.

### Create a voice session

With the API running:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/sessions" -Method POST -ContentType "application/json" -Body "{}"
```

Use the returned session information according to the application's response.

Actual voice operation depends on the API, worker, local model runtime, credentials, and audio environment being correctly configured.

## 9. Testing and Evaluation

The project uses pytest to validate individual components and their interactions.

Run the complete test suite:

```powershell
pytest -v
```

### Latest verified regression result

**260 tests passed — 0 failures**

Test execution date: **26 November 2026**

Execution time: approximately 121.84 seconds.

The test suite covers:

- Conversation engine behaviour.
- Multi-turn conversation management.
- Language-aware response instructions.
- Age and contact information extraction.
- Booking intent detection.
- Appointment slot selection.
- Booking confirmation, decline, and uncertainty handling.
- Scheduling workflow and provider behaviour.
- Knowledge retrieval and response grounding.
- Ollama client behaviour.
- LiveKit LLM and speech-recognition adapters.
- Voice service behaviour.
- Conversation persistence.
- Multilingual extraction tests.
- Error handling and fallback behaviour.

Passing automated tests demonstrate that the tested software behaviours work under the test conditions. They do not independently establish production reliability, multilingual speech quality, or commercial readiness.

## 10. Engineering Considerations

### Grounded responses

The agent is designed to use available community information rather than inventing services, prices, facilities, or care capabilities.

When the required information is unavailable, the agent should acknowledge the limitation and direct the caller to the community team.

### Booking integrity

The booking workflow uses explicit caller confirmation before creating a simulated booking.

Confirmation, decline, and uncertain responses are handled separately to reduce the risk of creating a booking without clear consent.

### Reliability

The conversation engine includes fallback handling for selected LLM failures.

Further work is required to evaluate reliability under extended conversations, service interruptions, and concurrent usage.

### Performance

The current local inference environment uses Llama 3.2 3B through Ollama.

Inference latency depends on hardware, model configuration, prompt length, and runtime. No verified GPU acceleration claim is made.

### Privacy

The application handles potentially sensitive information about prospective residents and their families.

A production deployment would require appropriate consent, data minimisation, access controls, retention policies, encryption, secure infrastructure, and applicable legal and regulatory review.

## 11. Current Limitations

The following limitations define the boundary between this portfolio prototype and a production service:

1. **Multilingual voice:** Complete multilingual spoken conversations have not been validated.
2. **Speech synthesis:** The configured Piper voice is English-language.
3. **Scheduling integration:** Booking is demonstrated through a mock provider, not live Calendly.
4. **External CRM:** Production external CRM synchronisation has not been established.
5. **Scalability:** Production load testing and concurrent-call capacity have not been established.
6. **Monitoring:** Production observability, alerting, and operational monitoring require further work.
7. **Commercial licensing:** Model, voice, dataset, and dependency licences must be reviewed before commercial deployment.

## 12. Roadmap

| Priority | Planned improvement |
|---|---|
| High | Improve speech-recognition accuracy in real-world conversations |
| High | Evaluate conversation quality, factual accuracy, and response latency |
| High | Complete privacy and licensing reviews |
| High | Integrate and validate live appointment scheduling |
| Medium | Integrate an external CRM |
| Medium | Improve repeat-caller recognition and lead lifecycle management |
| Medium | Evaluate Yoruba, Igbo, and Hausa speech recognition |
| Medium | Integrate commercially suitable multilingual speech synthesis |
| Future | Production deployment, monitoring, and scalability testing |

## 13. Project Significance

SeniorLiving AI demonstrates practical AI engineering across several interconnected areas:

- Real-time voice-agent architecture.
- Local LLM deployment and integration.
- Speech-to-text and text-to-speech pipelines.
- Context-aware conversational systems.
- Knowledge-grounded generation.
- Structured lead discovery and extraction.
- Appointment booking workflow orchestration.
- Persistent conversation storage.
- Multilingual pipeline experimentation.
- Automated software testing and reliability engineering.

The project demonstrates how individual AI components can be combined into a modular conversational application rather than simply presenting an isolated language-model prompt.

## 14. Disclaimer

WillowBrook Senior Living is a fictional demonstration community created for this portfolio project. It is not a real senior living facility.

SeniorLiving AI is a software engineering prototype. It is not a healthcare provider, does not provide medical advice, and is not an emergency-response service.

The prototype must not be relied upon to make clinical, medical, or care-placement decisions.

---

## Repository

**GitHub:** https://github.com/A-D-T-Workspace/senior-living-ai-voice-agent

**Project:** SeniorLiving AI — Intelligent Voice Sales & Appointment Booking Agent

**Status:** Functional AI voice-agent portfolio prototype

**Test Results:** 260 passed, 0 failed
