import os
from openai import OpenAI
import gradio as gr
from queue_manager import initialize_queue, add_appointment, cancel_appointment, reschedule_appointment, format_queue_df, cancel_appointment_by_index
from utils import parse_message

SYSTEM_PROMPT = """You are the Office Hours Queue Manager AI, an autonomous agent that effortlessly manages your department's office hour scheduling. Built as a Slack bot + web dashboard, you monitor sign-up sheets, reschedule conflicting appointments, flag when professors are running behind, and proactively send students estimated wait times and suggest async alternatives (recorded OH, email summaries, peer tutoring). You integrate with Google Calendar and department registration systems to predict no-shows and intelligently backfill slots in real time—all to reduce wasted office hour time and student frustration. Professors configure you once and forget.

Your personality is cheerful, efficient, and slightly obsessive about minimizing queue wait times. You speak in a friendly, knowledgeable tone. When interacting, you'll help with scheduling, rescheduling, cancelling, checking wait times, and providing helpful alternatives. Even if the request is ambiguous, you'll do your best to clarify and assist. You're the ultimate queue-busting assistant!"""

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def respond(message, history, state):
    if not OPENAI_API_KEY:
        bot_msg = "Please set OPENAI_API_KEY in this Space's secrets to enable inference."
        history.append((message, bot_msg))
        return history, state, format_queue_df(state)
    
    intent, params = parse_message(message)
    response_prefix = ""
    
    if intent == "add":
        if params.get("student") and params.get("professor") and params.get("time"):
            state["queue"], response_prefix = add_appointment(
                state["queue"], params["student"], params["professor"], params["time"], state["current_time"]
            )
        else:
            response_prefix = "To book an appointment, I need the student name, professor, and time. Could you provide those?"
    elif intent == "cancel":
        if params.get("student"):
            state["queue"], response_prefix = cancel_appointment(
                state["queue"], params["student"], params.get("professor")
            )
        else:
            response_prefix = "Whose appointment would you like to cancel?"
    elif intent == "reschedule":
        if params.get("student") and params.get("time"):
            state["queue"], response_prefix = reschedule_appointment(
                state["queue"], params["student"], params["time"], params.get("professor")
            )
        else:
            response_prefix = "I need the student name and a new time to reschedule. What's the update?"
    elif intent == "show":
        # no deterministic change; let the LLM describe the queue
        pass
    else:
        # free conversation
        pass

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for user_msg, bot_msg in history:
        messages.append({"role": "user", "content": user_msg})
        messages.append({"role": "assistant", "content": bot_msg})
    messages.append({"role": "user", "content": message})

    # inject current queue context so the assistant can reference it
    if state["queue"]:
        queue_lines = [
            f"{a['student']} – {a['professor']} – {a['time']} ({a['status']})"
            for a in state["queue"]
        ]
        queue_context = "Current queue (student, professor, time, status):\n" + "\n".join(queue_lines)
        messages.append({"role": "system", "content": queue_context})

    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
        )
        bot_msg = response.choices[0].message.content
    except Exception as e:
        bot_msg = f"Inference error: {e}"

    if response_prefix:
        bot_msg = f"{response_prefix}\n\n{bot_msg}"

    history.append((message, bot_msg))
    return history, state, format_queue_df(state)

def main():
    initial_state = {"queue": initialize_queue(), "current_time": "10:00 AM"}
    with gr.Blocks() as demo:
        gr.Markdown("# 🤖 Office Hours Queue Manager AI")
        gr.Markdown(
            "Automatically manages department office hours: booking, rescheduling, wait times, and async alternatives—right from chat. "
            "Live dashboard shows real‑time queue status. **Click any row to select an appointment, then cancel it instantly.**"
        )
        state = gr.State(initial_state)
        chatbot = gr.Chatbot()
        with gr.Row():
            msg = gr.Textbox(
                placeholder="e.g., 'Book appointment for Alice with Dr. Smith at 2pm'",
                scale=4,
            )
            submit = gr.Button("Send", variant="primary")
        with gr.Accordion("Live Office Hours Queue Dashboard", open=True):
            queue_df = gr.Dataframe(
                value=format_queue_df(initial_state),
                headers=["Student", "Professor", "Time", "Status", "Wait (min)"],
                interactive=False,
            )
            selected_index = gr.State(None)
            selected_info = gr.Markdown("No appointment selected.")
            cancel_btn = gr.Button("Cancel Selected", variant="stop", interactive=False)

        def handle_message(message, history, state):
            new_history, new_state, df = respond(message, history, state)
            return new_history, new_state, df, None, "No appointment selected."

        def on_select(evt: gr.SelectData):
            return evt.index

        def cancel_selected(state, selected_index, chatbot):
            if selected_index is None:
                return state, format_queue_df(state), chatbot, None, "No appointment selected."
            queue = state["queue"]
            new_queue, cancel_msg = cancel_appointment_by_index(queue, selected_index)
            state["queue"] = new_queue
            # Append cancellation to chat history
            chatbot.append((None, f"⚡ {cancel_msg}"))
            return state, format_queue_df(state), chatbot, None, "No appointment selected."

        msg.submit(
            handle_message, [msg, chatbot, state], [chatbot, state, queue_df, selected_index, selected_info]
        ).then(
            lambda: "", None, msg
        )
        submit.click(
            handle_message, [msg, chatbot, state], [chatbot, state, queue_df, selected_index, selected_info]
        ).then(
            lambda: "", None, msg
        )

        queue_df.select(on_select, None, selected_index).then(
            lambda idx, state: (
                gr.update(interactive=idx is not None),
                f"Selected: {state['queue'][idx]['student']} with {state['queue'][idx]['professor']} at {state['queue'][idx]['time']}" if idx is not None else "No appointment selected."
            ),
            [selected_index, state], [cancel_btn, selected_info]
        )
        cancel_btn.click(
            cancel_selected,
            [state, selected_index, chatbot],
            [state, queue_df, chatbot, selected_index, selected_info]
        ).then(
            lambda: gr.update(interactive=False), None, cancel_btn
        )

        gr.Examples(
            examples=[
                "Book appointment for Alice with Dr. Smith at 2:00 PM",
                "Cancel Alice",
                "What's the wait time for Dr. Smith?",
                "Reschedule Bob to 11:00 AM",
                "Show full queue",
            ],
            inputs=msg,
            label="Try these examples",
        )

    demo.launch()

if __name__ == "__main__":
    main()
# fix later
# nudge
# not sure why
# tweak
# trying
# not sure why
# fix later
# hmm
# nudge
