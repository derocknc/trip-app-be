import json
from flask import Blueprint, request, Response, stream_with_context, current_app
from langchain_core.messages import HumanMessage, AIMessageChunk

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    message = (data.get("message") or "").strip()
    thread_id = data.get("thread_id") or "default"
    household_id = data.get("household_id")

    if not message:
        return {"error": "message is required"}, 400

    agent = current_app.agent

    # Inject household_id into the message so the agent knows context is available
    user_content = message
    if household_id is not None:
        user_content = f"[household_id: {household_id}] {message}"

    config = {"configurable": {"thread_id": thread_id}}

    def generate():
        try:
            for msg_chunk, metadata in agent.stream(
                {"messages": [HumanMessage(content=user_content)]},
                config=config,
                stream_mode="messages",
            ):
                # Only stream text chunks from the agent node (not tool calls)
                if not isinstance(msg_chunk, AIMessageChunk):
                    continue
                if metadata.get("langgraph_node") != "agent":
                    continue

                content = msg_chunk.content
                if not content:
                    continue

                # Anthropic returns content as either a str or list of content blocks
                if isinstance(content, str):
                    yield f"data: {json.dumps({'text': content})}\n\n"
                elif isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text = block.get("text", "")
                            if text:
                                yield f"data: {json.dumps({'text': text})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
