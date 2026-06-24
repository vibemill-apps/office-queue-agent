import re

def parse_message(message):
    """
    Parse a user message to detect intent and extract parameters for the office-hours agent.
    Returns a dict with 'intent' and 'params' keys.
    """
    message_lower = message.lower()

    # Detect intent via keyword patterns
    if re.search(r'\b(book|schedule|add appointment|make appointment)\b', message_lower):
        intent = "add"
    elif re.search(r'\b(cancel|remove|delete)\b', message_lower):
        intent = "cancel"
    elif re.search(r'\b(reschedule|move|change time)\b', message_lower):
        intent = "reschedule"
    elif re.search(r'\b(show|queue|status|wait time|dashboard)\b', message_lower):
        intent = "show"
    else:
        return {"intent": "chat", "params": {}}

    # Extract parameters
    # Student name: preceded by "for" (e.g., "book appointment for Alice")
    student_match = re.search(r'(?:for|appointment for)\s+([A-Za-z]+)', message_lower)
    student = student_match.group(1).capitalize() if student_match else None

    # Professor: preceded by "with" or "professor"
    prof_match = re.search(r'(?:with|professor)\s+([A-Za-z]+(?:\s[A-Za-z]+)*)', message_lower)
    professor = prof_match.group(1).title() if prof_match else None

    # Time: preceded by "at" (e.g., "at 2pm", "at 3:00 PM")
    time_match = re.search(r'\bat\s+([\d:]+)\s?([ap]\.?m\.?)?', message_lower)
    time_str = None
    if time_match:
        base = time_match.group(1)
        ampm = time_match.group(2)
        if ampm:
            ampm_clean = ampm.replace('.', '').upper()
            time_str = f"{base} {ampm_clean}"
        else:
            # Assume PM by default for brevity
            time_str = f"{base} PM"

    return {"intent": intent, "params": {"student": student, "professor": professor, "time": time_str}}
