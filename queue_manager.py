import pandas as pd
from datetime import datetime

def initialize_queue():
    """Return a sample set of appointments for demonstration."""
    return [
        {"student": "Alice", "professor": "Dr. Smith", "time": "10:15 AM", "status": "Scheduled"},
        {"student": "Bob", "professor": "Dr. Smith", "time": "10:30 AM", "status": "Scheduled"},
        {"student": "Charlie", "professor": "Dr. Johnson", "time": "10:30 AM", "status": "Scheduled"},
        {"student": "Diana", "professor": "Dr. Lee", "time": "11:00 AM", "status": "Scheduled"},
    ]

def add_appointment(queue, student, professor, time_str, current_time):
    """Add a new appointment and return updated queue and a status message."""
    new_appt = {"student": student, "professor": professor, "time": time_str, "status": "Scheduled"}
    queue = queue + [new_appt]
    # Sort by time for a cleaner display
    queue.sort(key=lambda a: a["time"])
    return queue, f"Appointment for {student} with {professor} at {time_str} has been scheduled."

def cancel_appointment(queue, student, professor=None):
    """Cancel the first appointment matching the student (and optionally professor)."""
    for appt in queue:
        if appt["student"] == student and (professor is None or appt["professor"] == professor):
            queue.remove(appt)
            return queue, f"Appointment for {student} has been canceled."
    return queue, f"No appointment found for {student}."

def cancel_appointment_by_index(queue, index):
    """Cancel the appointment at the given index."""
    if 0 <= index < len(queue):
        appt = queue.pop(index)
        return queue, f"Appointment for {appt['student']} with {appt['professor']} at {appt['time']} has been cancelled."
    else:
        return queue, "Invalid selection."

def reschedule_appointment(queue, student, new_time, new_professor=None):
    """Reschedule the first appointment for the student."""
    for appt in queue:
        if appt["student"] == student:
            appt["time"] = new_time
            if new_professor:
                appt["professor"] = new_professor
            queue.sort(key=lambda a: a["time"])
            return queue, f"Appointment for {student} has been rescheduled to {new_time}."
    return queue, f"No appointment found for {student}."

def compute_wait(appt_time_str, current_time_str):
    """Return wait time in minutes between current_time and appointment time, 0 if already past."""
    fmt = "%I:%M %p"
    try:
        appt_time = datetime.strptime(appt_time_str, fmt)
        current_time = datetime.strptime(current_time_str, fmt)
    except ValueError:
        return "?"
    minutes = (appt_time - current_time).total_seconds() / 60
    return max(0, int(minutes))

def format_queue_df(state):
    """Convert state dict to a pandas DataFrame suitable for display."""
    queue = state.get("queue", [])
    current_time = state.get("current_time", "10:00 AM")
    rows = []
    for appt in queue:
        wait = compute_wait(appt["time"], current_time)
        rows.append([appt["student"], appt["professor"], appt["time"], appt["status"], wait])
    return pd.DataFrame(rows, columns=["Student", "Professor", "Time", "Status", "Wait (min)"])
