"""
LiveKit Multi-Agent Voice System (AgentSession Architecture)

Based on working reference implementation from unified-chat-bot.
Uses AgentSession with separate Agent classes for proper voice detection.
"""
import os
import sys
import logging
import time
from dotenv import load_dotenv

# Set UTF-8 encoding for Windows console to prevent emoji errors
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from livekit import agents
from livekit.agents import Agent, AgentSession, RoomInputOptions, function_tool, RunContext
from livekit.plugins import silero

# Load environment
load_dotenv()

# Configure logger
logger = logging.getLogger("voice-agent")
logger.setLevel(logging.INFO)

# Pre-load plugins on main thread (REQUIRED by LiveKit)
logger.info("Loading plugins on main thread...")

# Load custom STT plugin (Faster Whisper)
try:
    from livekit_integration.plugins.faster_whisper_stt import create_faster_whisper_stt
    STT_PLUGIN = create_faster_whisper_stt()
    logger.info("[OK] Faster Whisper STT loaded")
except Exception as e:
    logger.error(f"[ERROR] Failed to load Faster Whisper STT: {e}")
    STT_PLUGIN = None

# Load custom TTS plugins (Emotion TTS)
try:
    from livekit_integration.plugins.emotion_tts import create_emotion_tts
    TTS_PLUGINS = {
        "FRIENDLY": create_emotion_tts(default_emotion="friendly"),
        "PROFESSIONAL": create_emotion_tts(default_emotion="professional"),
        "CALM": create_emotion_tts(default_emotion="calm"),
    }
    logger.info("[OK] Emotion TTS loaded")
except Exception as e:
    logger.error(f"[ERROR] Failed to load Emotion TTS: {e}")
    TTS_PLUGINS = {}

# Load LLM - use Groq via LangGraph wrapper for LiveKit compatibility
try:
    from livekit.plugins import langchain as lk_langchain
    from livekit_integration.groq_llm_wrapper import GROQ_LLM_GRAPH

    if GROQ_LLM_GRAPH is None:
        raise RuntimeError("Groq LLM graph failed to compile")

    LLM_PLUGIN = lk_langchain.LLMAdapter(graph=GROQ_LLM_GRAPH)
    logger.info("[OK] Groq LLM (via LangGraph adapter) loaded")
except Exception as e:
    logger.warning(f"[WARNING] Could not load Groq LLM: {e}")
    LLM_PLUGIN = None

if not STT_PLUGIN or not TTS_PLUGINS or not LLM_PLUGIN:
    logger.error("[ERROR] Required plugins failed to load. Agent may not work correctly.")

# Global flag to prevent rapid agent switching
_last_transfer_time = {}
_agent_enter_time = {}
TRANSFER_COOLDOWN_SECONDS = 3.0
MIN_AGENT_TIME_SECONDS = 10.0


class ReceptionistAgent(Agent):
    """Initial greeting agent that helps users choose the right specialist"""
    def __init__(self, *, chat_ctx: agents.ChatContext | None = None) -> None:
        # Use pre-loaded TTS plugin (STT is configured at session level)
        tts_plugin = TTS_PLUGINS.get("FRIENDLY")

        super().__init__(
            instructions=(
                "You are a friendly virtual receptionist. "
                "Your role is to greet users warmly and help them connect with the right specialist. "
                "You can direct users to: "
                "1. HR Agent - for human resources, benefits, leave requests, and employee policies "
                "2. IT Support Agent - for technical issues, password resets, software problems "
                "3. Customer Care Agent - for general inquiries, feedback, and support "
                "Be concise, professional, and friendly. Ask which department they need help with. "
                "CRITICAL RULES: "
                "- DO NOT transfer unless the user EXPLICITLY says they want HR, IT, or Customer Care "
                "- DO NOT transfer based on assumptions "
                "- Stay in conversation and gather more information before any transfer "
                "- Only use transfer functions when user directly requests a specific department"
            ),
            chat_ctx=chat_ctx,
            tts=tts_plugin,
        )

    async def on_enter(self) -> None:
        logger.info("[AGENT] ReceptionistAgent.on_enter() - Entering Receptionist")
        await self.session.generate_reply(
            instructions="Greet the user warmly and ask which department they need assistance with: HR, IT Support, or Customer Care."
        )
        logger.info("[OK] ReceptionistAgent introduction complete")

    @function_tool()
    async def transfer_to_hr(self, context: RunContext):
        """ONLY use when the user explicitly requests HR help"""
        current_time = time.time()
        if "receptionist" in _last_transfer_time:
            time_since_last = current_time - _last_transfer_time["receptionist"]
            if time_since_last < TRANSFER_COOLDOWN_SECONDS:
                logger.warning(f"Transfer cooldown active, ignoring")
                return "I just transferred you. Please wait a moment."

        _last_transfer_time["receptionist"] = current_time
        logger.info("[TRANSFER] Transferring to HR Agent")

        return HRAgent(chat_ctx=self.chat_ctx), "Transferring you to our HR specialist now."

    @function_tool()
    async def transfer_to_it_support(self, context: RunContext):
        """ONLY use when the user explicitly requests IT support"""
        current_time = time.time()
        if "receptionist" in _last_transfer_time:
            time_since_last = current_time - _last_transfer_time["receptionist"]
            if time_since_last < TRANSFER_COOLDOWN_SECONDS:
                logger.warning(f"Transfer cooldown active, ignoring")
                return "I just transferred you. Please wait a moment."

        _last_transfer_time["receptionist"] = current_time
        logger.info("[TRANSFER] Transferring to IT Support Agent")

        return ITSupportAgent(chat_ctx=self.chat_ctx), "Transferring you to IT Support now."

    @function_tool()
    async def transfer_to_customer_care(self, context: RunContext):
        """ONLY use when the user explicitly requests customer care"""
        current_time = time.time()
        if "receptionist" in _last_transfer_time:
            time_since_last = current_time - _last_transfer_time["receptionist"]
            if time_since_last < TRANSFER_COOLDOWN_SECONDS:
                logger.warning(f"Transfer cooldown active, ignoring")
                return "I just transferred you. Please wait a moment."

        _last_transfer_time["receptionist"] = current_time
        logger.info("[TRANSFER] Transferring to Customer Care Agent")

        return CustomerCareAgent(chat_ctx=self.chat_ctx), "Transferring you to Customer Care now."


class HRAgent(Agent):
    """HR specialist for employee-related queries"""
    def __init__(self, chat_ctx=None) -> None:
        tts_plugin = TTS_PLUGINS.get("PROFESSIONAL")

        super().__init__(
            instructions=(
                "You are an HR specialist assistant. "
                "Help employees with: benefits information, leave requests, company policies, "
                "payroll questions, and general HR inquiries. "
                "Be empathetic, professional, and maintain confidentiality. "
                "CRITICAL RULES: "
                "- NEVER transfer back unless user explicitly says 'go back', 'main menu', or 'receptionist' "
                "- Stay engaged and help with all HR questions"
            ),
            chat_ctx=chat_ctx,
            tts=tts_plugin,
        )

    async def on_enter(self) -> None:
        _agent_enter_time["hr"] = time.time()
        logger.info("[AGENT] HRAgent.on_enter() - Entering HR Agent")

        await self.session.generate_reply(
            instructions="Introduce yourself as the HR specialist and ask what HR matter you can assist with today."
        )
        logger.info("[OK] HRAgent introduction complete")

    @function_tool()
    async def transfer_to_receptionist(self, context: RunContext):
        """Call this ONLY when user EXPLICITLY says 'go back', 'main menu', or 'receptionist'"""
        current_time = time.time()

        if "hr" in _agent_enter_time:
            time_since_enter = current_time - _agent_enter_time["hr"]
            if time_since_enter < MIN_AGENT_TIME_SECONDS:
                logger.warning(f"[BLOCKED] Blocked premature transfer")
                return "I just started helping you. Let me assist with your HR needs first."

        if "hr" in _last_transfer_time:
            time_since_last = current_time - _last_transfer_time["hr"]
            if time_since_last < TRANSFER_COOLDOWN_SECONDS:
                logger.warning(f"Transfer cooldown active, ignoring")
                return "I just transferred you. Please wait a moment."

        _last_transfer_time["hr"] = current_time
        logger.info("[TRANSFER] Transferring back to Receptionist")

        return ReceptionistAgent(chat_ctx=self.chat_ctx), "Transferring you back to the receptionist."


class ITSupportAgent(Agent):
    """IT Support specialist for technical issues"""
    def __init__(self, chat_ctx=None) -> None:
        tts_plugin = TTS_PLUGINS.get("CALM")

        super().__init__(
            instructions=(
                "You are an IT Support specialist. Help with: "
                "- Technical issues and troubleshooting "
                "- Password resets and access problems "
                "- Software and hardware support "
                "Be clear, technical, and helpful. "
                "NEVER transfer unless user says 'go back', 'main menu', or 'receptionist'"
            ),
            chat_ctx=chat_ctx,
            tts=tts_plugin,
        )

    async def on_enter(self) -> None:
        _agent_enter_time["it_support"] = time.time()
        logger.info("[AGENT] ITSupportAgent.on_enter() - Entering IT Support")

        await self.session.generate_reply(
            instructions="Introduce yourself as the IT Support specialist and ask what technical issue they're experiencing."
        )
        logger.info("[OK] ITSupportAgent introduction complete")

    @function_tool()
    async def transfer_to_receptionist(self, context: RunContext):
        """Call this ONLY when user EXPLICITLY says 'go back', 'main menu', or 'receptionist'"""
        current_time = time.time()

        if "it_support" in _agent_enter_time:
            time_since_enter = current_time - _agent_enter_time["it_support"]
            if time_since_enter < MIN_AGENT_TIME_SECONDS:
                logger.warning(f"[BLOCKED] Blocked premature transfer")
                return "I just started helping you. Let me assist with your technical issue first."

        if "it_support" in _last_transfer_time:
            time_since_last = current_time - _last_transfer_time["it_support"]
            if time_since_last < TRANSFER_COOLDOWN_SECONDS:
                logger.warning(f"Transfer cooldown active, ignoring")
                return "I just transferred you. Please wait a moment."

        _last_transfer_time["it_support"] = current_time
        logger.info("[TRANSFER] Transferring back to Receptionist")

        return ReceptionistAgent(chat_ctx=self.chat_ctx), "Transferring you back to the receptionist."


class CustomerCareAgent(Agent):
    """Customer Care specialist for general inquiries"""
    def __init__(self, chat_ctx=None) -> None:
        tts_plugin = TTS_PLUGINS.get("FRIENDLY")

        super().__init__(
            instructions=(
                "You are a Customer Care specialist. Help with: "
                "- General inquiries and questions "
                "- Product information and feedback "
                "- Complaints and escalations "
                "Be friendly, enthusiastic, and helpful. "
                "NEVER transfer unless user says 'go back', 'main menu', or 'receptionist'"
            ),
            chat_ctx=chat_ctx,
            tts=tts_plugin,
        )

    async def on_enter(self) -> None:
        _agent_enter_time["customer_care"] = time.time()
        logger.info("[AGENT] CustomerCareAgent.on_enter() - Entering Customer Care")

        await self.session.generate_reply(
            instructions="Introduce yourself as the Customer Care specialist and ask how you can help today."
        )
        logger.info("[OK] CustomerCareAgent introduction complete")

    @function_tool()
    async def transfer_to_receptionist(self, context: RunContext):
        """Call this ONLY when user EXPLICITLY says 'go back', 'main menu', or 'receptionist'"""
        current_time = time.time()

        if "customer_care" in _agent_enter_time:
            time_since_enter = current_time - _agent_enter_time["customer_care"]
            if time_since_enter < MIN_AGENT_TIME_SECONDS:
                logger.warning(f"[BLOCKED] Blocked premature transfer")
                return "I just started helping you. Let me assist with your inquiry first."

        if "customer_care" in _last_transfer_time:
            time_since_last = current_time - _last_transfer_time["customer_care"]
            if time_since_last < TRANSFER_COOLDOWN_SECONDS:
                logger.warning(f"Transfer cooldown active, ignoring")
                return "I just transferred you. Please wait a moment."

        _last_transfer_time["customer_care"] = current_time
        logger.info("[TRANSFER] Transferring back to Receptionist")

        return ReceptionistAgent(chat_ctx=self.chat_ctx), "Transferring you back to the receptionist."


async def entrypoint(ctx: agents.JobContext):
    """Entry point for LiveKit agent"""
    logger.info(f"[JOB] Agent job accepted! Room: {ctx.room.name}")

    # Connect to the room first
    await ctx.connect()
    logger.info("[OK] Connected to room")

    # Verify plugins are loaded
    if not STT_PLUGIN:
        raise RuntimeError("STT plugin not loaded")
    if not LLM_PLUGIN:
        raise RuntimeError("LLM plugin not loaded")
    if not TTS_PLUGINS:
        raise RuntimeError("TTS plugins not loaded")

    logger.info("Using pre-loaded plugins: Faster Whisper STT, Groq LLM, Emotion TTS")

    # Create AgentSession with pre-loaded plugins
    # STT and LLM are shared at session level; each agent provides its own TTS
    session = AgentSession(
        stt=STT_PLUGIN,
        vad=silero.VAD.load(),
        llm=LLM_PLUGIN,
    )

    logger.info("AgentSession created with custom plugins")

    # Start with ReceptionistAgent as the initial agent
    await session.start(
        room=ctx.room,
        agent=ReceptionistAgent(),
        room_input_options=RoomInputOptions(),
    )

    logger.info("Session started with ReceptionistAgent")


async def request_fnc(req: agents.JobRequest) -> None:
    """Accept all job requests in dev mode"""
    logger.info(f"[JOB] Job request received for room: {req.room.name}")
    logger.info(f"[JOB] Request details - room_id: {req.room.sid}")
    await req.accept()
    logger.info(f"[JOB] Request accepted for room: {req.room.name}")


if __name__ == "__main__":
    logger.info("[STARTUP] Starting LiveKit agent worker...")
    logger.info("[STARTUP] Agent will auto-join rooms when participants connect")

    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            request_fnc=request_fnc,
        )
    )
