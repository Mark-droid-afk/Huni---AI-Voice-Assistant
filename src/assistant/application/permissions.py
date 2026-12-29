"""One place for what needs approval, what privacy blocks, and what gets logged."""
import dataclasses, os
from datetime import datetime

CONFIRM = {"complete_item", "calendar_add", "run_routine", "open_my_app", "explain_screen",
           "read_clipboard", "open_website", "email_draft", "search_in_files"}
PRIVATE = {"read_pdf", "read_clipboard", "explain_screen", "find_files", "search_in_files"}

def guard(skills, ask, log_path="activity.log"):
    def wrap(skill):
        def run(**args):
            if skill.name in PRIVATE and os.getenv("PRIVACY") == "1":
                return "Blocked by the privacy switch."
            detail = ", ".join(map(str, args.values()))
            if skill.name in CONFIRM and not ask(f"Allow this: {skill.description}? {detail}"):
                return "The user did not allow it."
            with open(log_path, "a", encoding="utf-8") as log:
                log.write(f"{datetime.now():%m-%d %H:%M}  {skill.name}\n")
            return skill.run(**args)
        return dataclasses.replace(skill, run=run)
    return {name: wrap(skill) for name, skill in skills.items()}
