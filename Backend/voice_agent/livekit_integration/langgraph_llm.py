"""
LangGraph LLM Adapter for LiveKit

Implements the LiveKit LLM interface to use our LangGraph multi-agent
orchestrator with the new LiveKit agents API (v1.3.10+).

This allows all existing multi-agent routing logic to work with LiveKit's
voice pipeline.
"""
import asyncio
import logging
from typing import AsyncIterator, Optional, Any
from dataclasses import dataclass

from livekit.agents import llm
from livekit.agents.llm import ChatContext, ChatMessage, ChatRole, LLMStream, ChatChunk, ChoiceDelta

# Import our orchestrator
from langgraph_core import MultiAgentOrchestrator, create_orchestrator

logger = logging.getLogger(__name__)


class LangGraphLLMStream(LLMStream):
    """Stream that yields the LangGraph response as chunks"""

    def __init__(
        self,
        response_text: str,
        chat_ctx: ChatContext,
        emotion: str = "friendly",
        agent_id: str = "receptionist"
    ):
        super().__init__(
            chat_ctx=chat_ctx,
            fnc_name=None,
            fnc_arguments=None
        )
        self._response_text = response_text
        self._emotion = emotion
        self._agent_id = agent_id
        self._yielded = False

    async def __anext__(self) -> ChatChunk:
        """Yield the response as a ChatChunk"""
        if self._yielded:
            raise StopAsyncIteration

        self._yielded = True

        # Return a properly formatted ChatChunk
        return ChatChunk(
            choices=[
                ChoiceDelta(
                    delta=ChatMessage(
                        role="assistant",
                        content=self._response_text
                    ),
                    index=0
                )
            ]
        )


class LangGraphLLM(llm.LLM):
    """LiveKit LLM that uses LangGraph multi-agent orchestrator

    This adapter allows the full multi-agent system to work with
    LiveKit's voice pipeline while maintaining:
    - Agent routing (Receptionist, HR, IT, Customer Care)
    - Conversation history
    - Emotion-based responses
    - Transfer detection
    """

    def __init__(self, orchestrator: Optional[MultiAgentOrchestrator] = None):
        """Initialize the LangGraph LLM adapter

        Args:
            orchestrator: Optional pre-configured orchestrator
        """
        super().__init__()
        self.orchestrator = orchestrator or create_orchestrator()
        self._last_emotion = "friendly"
        self._last_agent = "receptionist"

    def chat(
        self,
        *,
        chat_ctx: ChatContext,
        tools: list = None,
        conn_options: Any = None,
        parallel_tool_calls: Any = None,
        tool_choice: Any = None,
        extra_kwargs: Any = None
    ) -> LLMStream:
        """Process chat using LangGraph orchestrator

        Args:
            chat_ctx: Chat context with conversation history
            tools: Not used (we handle tools internally)
            conn_options: Connection options (not used)
            parallel_tool_calls: Not used
            tool_choice: Not used
            extra_kwargs: Not used

        Returns:
            LLMStream with the agent response
        """
        logger.info(f"[LLM] chat() called with {len(chat_ctx.items)} messages")

        # Extract the latest user message from context
        user_message = ""
        for msg in reversed(chat_ctx.items):
            # ChatRole is a string literal type, not an enum
            if hasattr(msg, 'role') and msg.role == "user":
                if hasattr(msg, 'text_content'):
                    user_message = msg.text_content
                elif hasattr(msg, 'content'):
                    user_message = str(msg.content)
                break

        if not user_message:
            # No user message found (greeting request from LiveKit)
            # Return a proper greeting instead of empty string to prevent session pause
            greeting = "Hello! How can I help you today?"
            self._last_emotion = "friendly"
            self._last_agent = "receptionist"
            logger.info(f"[LLM] Returning greeting: {greeting}")
            return LangGraphLLMStream(
                response_text=greeting,
                chat_ctx=chat_ctx,
                emotion="friendly",
                agent_id="receptionist"
            )

        logger.info(f"[LLM] Processing user message: {user_message[:50]}...")

        # Process through LangGraph orchestrator (synchronous)
        try:
            result = self.orchestrator.process_turn(user_message)

            response = result.get("response", "")
            self._last_emotion = result.get("emotion", "friendly")
            self._last_agent = result.get("current_agent", "receptionist")

            logger.info(f"Agent [{self._last_agent}] ({self._last_emotion}): {response[:50]}...")

            return LangGraphLLMStream(
                response_text=response,
                chat_ctx=chat_ctx,
                emotion=self._last_emotion,
                agent_id=self._last_agent
            )

        except Exception as e:
            logger.error(f"LangGraph error: {e}")
            return LangGraphLLMStream(
                response_text="I apologize, I'm having trouble processing that. Please try again.",
                chat_ctx=chat_ctx,
                emotion="calm",
                agent_id="receptionist"
            )

    def get_last_emotion(self) -> str:
        """Get emotion from last response for TTS"""
        return self._last_emotion

    def get_last_agent(self) -> str:
        """Get which agent responded"""
        return self._last_agent

    def reset(self):
        """Reset conversation state"""
        self.orchestrator.reset_session()
        self._last_emotion = "friendly"
        self._last_agent = "receptionist"
        logger.info("Conversation reset")


def create_langgraph_llm() -> LangGraphLLM:
    """Factory function to create LangGraph LLM

    Returns:
        Configured LangGraphLLM instance
    """
    orchestrator = create_orchestrator()
    return LangGraphLLM(orchestrator)
