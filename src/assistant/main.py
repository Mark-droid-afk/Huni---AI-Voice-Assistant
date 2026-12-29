import sys
from dotenv import load_dotenv
from .application.assistant import Assistant
from .domain.models import Skill
from .infrastructure.history import JsonHistory
from .infrastructure.database import SqliteRepository
from .infrastructure.fallback import FallbackLLM
from .infrastructure.speech import Speech
from .skills import calendar, computer, extras, more, plus, productivity, web

def create():
    load_dotenv()
    llm, repo = FallbackLLM(), SqliteRepository()
    speech = Speech(llm)
    alerts = [lambda text: print(f"\nAlert: {text}\a")]
    notify = lambda text: alerts[0](text)
    skills = [*productivity.build(repo, notify), *web.build(repo), *computer.build(llm), *calendar.build(), *extras.build(repo), *more.build(repo)]
    assistant = Assistant(llm, skills, JsonHistory())
    assistant.facts = lambda: [r[1] for r in repo.list("fact")]

    def set_language(language):
        assistant.language = language
        return "Language set."
    assistant.skills["set_language"] = Skill("set_language", "Change reply language", set_language,
                                             {"language": "English, Filipino or Taglish"})
    assistant.repo, assistant.alerts = repo, alerts
    plus.install(assistant, repo)
    return assistant, speech

def main():
    assistant, speech = create()
    if "--cli" not in sys.argv:
        from .presentation.window import run
    else:
        from .presentation.cli import run
    run(assistant, speech)

if __name__ == "__main__":
    main()
