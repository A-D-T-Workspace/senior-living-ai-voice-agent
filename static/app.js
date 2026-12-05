const statusElement = document.getElementById("status");
const recordButton = document.getElementById("recordButton");
const stopButton = document.getElementById("stopButton");
const callerText = document.getElementById("callerText");
const agentResponse = document.getElementById("agentResponse");

const liveStartButton = document.getElementById("liveStartButton");
const liveStopButton = document.getElementById("liveStopButton");
const remoteAudio = document.getElementById("remoteAudio");

const CALLER_PLACEHOLDER = "Your message will appear here.";
const AGENT_PLACEHOLDER = "Your assistant's response will appear here.";

let sessionId = null;
let mediaRecorder = null;
let audioChunks = [];
let audioStream = null;
let liveRoom = null;

function appendMessage(element, message, placeholder) {
    const text = (message || "").trim();

    if (!text || !element) return;

    const existingText = element.textContent.trim();

    if (
        existingText === placeholder ||
        existingText === ""
    ) {
        element.textContent = text;
    } else {
        element.textContent += "\n\n" + text;
    }
}

async function initializeSession() {
    try {
        statusElement.textContent = "Creating conversation session...";

        const response = await fetch("/sessions", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Could not create conversation session.");
        }

        const data = await response.json();

        sessionId = data.session_id;

        statusElement.textContent =
            "Ready. Choose a voice interaction mode.";

        recordButton.disabled = false;
        liveStartButton.disabled = false;

    } catch (error) {
        console.error("Session initialization error:", error);
        statusElement.textContent = error.message;
    }
}

async function startRecording() {
    try {
        if (!navigator.mediaDevices?.getUserMedia) {
            throw new Error(
                "Your browser does not support microphone recording."
            );
        }

        audioStream = await navigator.mediaDevices.getUserMedia({
            audio: true
        });

        let options = {};

        if (MediaRecorder.isTypeSupported("audio/webm;codecs=opus")) {
            options.mimeType = "audio/webm;codecs=opus";
        } else if (MediaRecorder.isTypeSupported("audio/webm")) {
            options.mimeType = "audio/webm";
        } else if (MediaRecorder.isTypeSupported("audio/mp4")) {
            options.mimeType = "audio/mp4";
        }

        mediaRecorder = new MediaRecorder(audioStream, options);

        audioChunks = [];

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = uploadRecording;

        mediaRecorder.start();

        recordButton.disabled = true;
        stopButton.disabled = false;

        statusElement.textContent = "Listening... Speak now.";

    } catch (error) {
        console.error("Recording error:", error);

        statusElement.textContent =
            `Microphone error: ${error.message}`;

        stopMicrophone();
    }
}

function stopMicrophone() {
    if (audioStream) {
        audioStream.getTracks().forEach(track => track.stop());
        audioStream = null;
    }
}

function stopRecording() {
    if (
        mediaRecorder &&
        mediaRecorder.state === "recording"
    ) {
        mediaRecorder.stop();

        stopMicrophone();

        stopButton.disabled = true;

        statusElement.textContent =
            "Processing your message...";
    }
}

async function uploadRecording() {
    try {
        const mimeType = mediaRecorder.mimeType || "audio/webm";

        const audioBlob = new Blob(audioChunks, {
            type: mimeType
        });

        if (audioBlob.size === 0) {
            throw new Error(
                "No audio was recorded. Please try again."
            );
        }

        const extension = mimeType.includes("mp4") ? "mp4" :
            mimeType.includes("ogg") ? "ogg" :
            mimeType.includes("wav") ? "wav" : "webm";

        const formData = new FormData();

        formData.append("session_id", sessionId);

        formData.append(
            "audio",
            audioBlob,
            `recording.${extension}`
        );

        const response = await fetch("/voice/process", {
            method: "POST",
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();

            throw new Error(
                errorData.detail || "Voice processing failed."
            );
        }

        const caller = response.headers.get("X-Caller-Text");
        const assistant = response.headers.get("X-Agent-Response");

        callerText.textContent =
            caller || "No transcription available.";

        agentResponse.textContent =
            assistant || "No response available.";

        const responseAudio = await response.blob();

        const audioUrl = URL.createObjectURL(responseAudio);

        const player = new Audio(audioUrl);

        player.onended = () => {
            URL.revokeObjectURL(audioUrl);
        };

        await player.play();

        statusElement.textContent =
            "Response delivered. You can speak again.";

    } catch (error) {
        console.error("Audio upload error:", error);

        statusElement.textContent = error.message;

    } finally {
        recordButton.disabled = false;
        stopButton.disabled = true;
    }
}

async function startLiveConversation() {
    try {
        if (!sessionId) {
            throw new Error("Conversation session is not ready.");
        }

        if (!window.LivekitClient) {
            throw new Error(
                "LiveKit SDK failed to load. Refresh the page and try again."
            );
        }

        liveStartButton.disabled = true;
        recordButton.disabled = true;

        callerText.textContent = CALLER_PLACEHOLDER;
        agentResponse.textContent = AGENT_PLACEHOLDER;

        statusElement.textContent =
            "Generating secure LiveKit access...";

        const tokenResponse = await fetch(
            `/sessions/${sessionId}/livekit-token`,
            { method: "POST" }
        );

        if (!tokenResponse.ok) {
            throw new Error(
                "Could not generate LiveKit access token."
            );
        }

        const credentials = await tokenResponse.json();

        liveRoom = new LivekitClient.Room({
            adaptiveStream: true,
            dynacast: true
        });

        liveRoom.registerTextStreamHandler(
            "lk.transcription",

            async (reader, participantInfo) => {
                try {
                    const message = (
                        await reader.readAll()
                    ).trim();

                    const attributes =
                        reader.info?.attributes || {};

                    const speakerIdentity =
                        participantInfo?.identity || "";

                    const finalValue =
                        attributes["lk.transcription_final"];

                    const isFinal =
                        finalValue === true ||
                        finalValue === "true";

                    console.log("LIVE TRANSCRIPTION:", message);
                    console.log("SPEAKER:", speakerIdentity);
                    console.log("ATTRIBUTES:", attributes);
                    console.log("IS FINAL:", isFinal);

                    if (!message || !isFinal) {
                        return;
                    }

                    const isAgent =
                        speakerIdentity.startsWith("agent-");

                    if (isAgent) {
                        appendMessage(
                            agentResponse,
                            message,
                            AGENT_PLACEHOLDER
                        );

                        console.log(
                            "ASSISTANT MESSAGE DISPLAYED:",
                            message
                        );

                    } else {
                        appendMessage(
                            callerText,
                            message,
                            CALLER_PLACEHOLDER
                        );

                        console.log(
                            "CALLER MESSAGE DISPLAYED:",
                            message
                        );
                    }

                } catch (error) {
                    console.error(
                        "Transcription display error:",
                        error
                    );
                }
            }
        );

        liveRoom.on(
            LivekitClient.RoomEvent.TrackSubscribed,

            (track) => {
                if (
                    track.kind === LivekitClient.Track.Kind.Audio
                ) {
                    const audioElement = track.attach();

                    remoteAudio.appendChild(audioElement);
                }
            }
        );

        liveRoom.on(
            LivekitClient.RoomEvent.TrackUnsubscribed,

            (track) => {
                track.detach().forEach(element => {
                    element.remove();
                });
            }
        );

        liveRoom.on(
            LivekitClient.RoomEvent.Disconnected,

            () => {
                remoteAudio.innerHTML = "";

                liveRoom = null;

                liveStartButton.disabled = false;
                liveStopButton.disabled = true;
                recordButton.disabled = false;

                statusElement.textContent =
                    "Live conversation disconnected.";
            }
        );

        statusElement.textContent =
            "Connecting to your voice assistant...";

        await liveRoom.connect(
            credentials.server_url,
            credentials.participant_token
        );

        await liveRoom.localParticipant.setMicrophoneEnabled(true);

        liveStopButton.disabled = false;

        statusElement.textContent =
            "Connected. Speak naturally with your SeniorLiving AI assistant.";

        console.log("LiveKit conversation connected successfully.");

    } catch (error) {
        console.error("Live conversation error:", error);

        if (liveRoom) {
            await liveRoom.disconnect();
            liveRoom = null;
        }

        liveStartButton.disabled = false;
        liveStopButton.disabled = true;
        recordButton.disabled = false;

        statusElement.textContent =
            `Live voice error: ${error.message}`;
    }
}

async function stopLiveConversation() {
    if (liveRoom) {
        statusElement.textContent =
            "Ending live conversation...";

        await liveRoom.disconnect();

        liveRoom = null;
    }

    remoteAudio.innerHTML = "";

    liveStartButton.disabled = false;
    liveStopButton.disabled = true;
    recordButton.disabled = false;

    statusElement.textContent =
        "Live conversation ended.";
}

recordButton.addEventListener(
    "click",
    startRecording
);

stopButton.addEventListener(
    "click",
    stopRecording
);

liveStartButton.addEventListener(
    "click",
    startLiveConversation
);

liveStopButton.addEventListener(
    "click",
    stopLiveConversation
);

initializeSession();
