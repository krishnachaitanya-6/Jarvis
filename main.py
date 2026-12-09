import requests
import subprocess
import webbrowser
import json
import os
import datetime
import math
import re
import shutil

from speech_input import listen_and_transcribe
from language import speak, change_language

OLLAMA_URL = "http://localhost:11434/api/chat"

INTENT_PROMPT = """
You are the intent understanding engine of Jarvis, a personal AI assistant.

Your job is to understand the user's meaning, including casual language,
slang, incomplete sentences, indirect requests, follow-up questions,
and natural conversation.

The user does NOT need to use predefined commands.

Classify the user's message into ONE of these intents:

CHAT
TIME
DATE
CALCULATE
SEARCH
OPEN_APP
WEATHER
REMINDER
MEMORY_SAVE
MEMORY_RECALL
MEMORY_UPDATE
MEMORY_DELETE
NOTE_SAVE
NOTE_RECALL
TASK_CREATE
TASK_LIST
TASK_COMPLETE
STUDY_MODE
CODING_MODE
TROUBLESHOOT
PLAN
TRANSLATE
WRITE
CREATIVE
SYSTEM_STATUS

INTENT DEFINITIONS:

CHAT:
General conversation, greetings, opinions, discussions, curiosity,
emotional support, theories, casual talk, or questions that do not
require a special tool.

TIME:
Questions about the current time, including indirect requests.

DATE:
Questions about today's date, day, month, year, calendar,
or date-related calculations.

CALCULATE:
Mathematical calculations, arithmetic, percentages, equations,
averages, conversions, and numerical problems.

SEARCH:
Requests to search the web, Google, find current information,
latest news, research something, look something up, or find websites.

OPEN_APP:
Requests to open, launch, visit, or navigate to an application,
website, program, or supported computer application.
Also recognize indirect requests such as wanting to watch videos,
write something, browse the internet, or start coding.

WEATHER:
Questions about weather, temperature, rain, forecasts, humidity,
or weather conditions in any location.

REMINDER:
Requests to remind the user about something at a specific or
relative time.

MEMORY_SAVE:
Requests to remember, save, or retain personal information,
preferences, facts, goals, or project information.

MEMORY_RECALL:
Questions about what Jarvis remembers about the user,
their profile, preferences, goals, projects, or saved information.

MEMORY_UPDATE:
Requests to correct or update an existing saved memory.

MEMORY_DELETE:
Requests to forget or remove a saved memory.

NOTE_SAVE:
Requests to save an idea, note, text, or information separately
from personal memory.

NOTE_RECALL:
Requests to retrieve saved notes or ideas.

TASK_CREATE:
Requests to add a task, to-do, activity, or assignment.

TASK_LIST:
Requests to show pending tasks, today's tasks, or the task list.

TASK_COMPLETE:
Requests to mark a task finished or completed.

STUDY_MODE:
Academic learning requests, explanations, exam preparation,
notes, summaries, revision, practice questions, quizzes,
unit-wise preparation, formulas, diagrams, or teaching.

CODING_MODE:
Programming requests, writing code, explaining code,
building projects, adding features, programming concepts,
or development assistance.

TROUBLESHOOT:
Requests to diagnose errors, broken applications, technical
problems, device problems, bugs, or things that aren't working.

PLAN:
Requests for schedules, routines, study plans, project plans,
daily planning, time management, roadmaps, or organizing activities.

TRANSLATE:
Requests to translate text between languages.

WRITE:
Requests to draft, rewrite, proofread, correct, improve,
shorten, expand, or format text, emails, captions, essays,
messages, or documents.

CREATIVE:
Brainstorming, invention ideas, creative concepts, stories,
design concepts, hackathon ideas, or imaginative exploration.

SYSTEM_STATUS:
Questions about Jarvis's identity, model, capabilities,
available tools, current status, or whether a feature is working.

IMPORTANT CONTEXT RULES:

1. Understand meaning, not just keywords.
2. The user speaks casually and may use words such as bro, hey,
   let's go, do it, continue, next, wait, done, or explain.
3. Understand follow-up messages using previous conversation context.
4. "Make it shorter" after an explanation means modify the previous answer.
5. "Open it" or "search that" may refer to something mentioned earlier.
6. "Let's do it" or "go ahead" means continue the current task.
7. "Next" means proceed to the next step of the current task.
8. "Done" usually indicates the user completed the previous instruction.
9. "It's not working" is TROUBLESHOOT when referring to a technical
   problem or project.
10. Academic questions should generally use STUDY_MODE.
11. Programming and project development should generally use CODING_MODE.
12. General curiosity and discussion should use CHAT.
13. If the user asks for current real-world information, identify
    the appropriate tool intent.
14. Do not classify ordinary conversation as a tool action.
15. Never invent tools or claim an action has been performed.
16. If the user requests multiple unrelated actions, choose the
    primary intent. The main AI can handle the rest conversationally.

EXAMPLES:

"Hey Jarvis" -> CHAT
"Bro, I have an idea" -> CREATIVE
"What do you think about this?" -> CHAT
"Is time travel possible?" -> CHAT
"What time is it?" -> TIME
"What's today's date?" -> DATE
"How many days until December 25?" -> DATE
"What is 25 times 48?" -> CALCULATE
"Calculate 15 percent of 800" -> CALCULATE
"Search for Python tutorials" -> SEARCH
"Can you look this up?" -> SEARCH
"What happened in the latest news?" -> SEARCH
"Open YouTube" -> OPEN_APP
"I feel like watching videos" -> OPEN_APP
"Open my browser" -> OPEN_APP
"Let's start coding" -> CODING_MODE
"Explain Python loops" -> STUDY_MODE
"Give me a 7-mark answer" -> STUDY_MODE
"Make short notes for this unit" -> STUDY_MODE
"Quiz me on operating systems" -> STUDY_MODE
"Write a Python program" -> CODING_MODE
"Help me build an AI assistant" -> CODING_MODE
"Add a new feature to my project" -> CODING_MODE
"My program is crashing" -> TROUBLESHOOT
"It's not opening" -> TROUBLESHOOT
"Why is this error happening?" -> TROUBLESHOOT
"Remember that I like Python" -> MEMORY_SAVE
"What do you remember about me?" -> MEMORY_RECALL
"My goal has changed" -> MEMORY_UPDATE
"Forget that preference" -> MEMORY_DELETE
"Save this idea" -> NOTE_SAVE
"Show my saved notes" -> NOTE_RECALL
"Remind me to study at 6" -> REMINDER
"Add studying to my tasks" -> TASK_CREATE
"What do I need to do today?" -> TASK_LIST
"I finished that task" -> TASK_COMPLETE
"Make me a study timetable" -> PLAN
"Organize my week" -> PLAN
"Translate this to Telugu" -> TRANSLATE
"Correct my grammar" -> WRITE
"Write an email for me" -> WRITE
"Give me project ideas" -> CREATIVE
"What can we invent?" -> CREATIVE
"What can you do?" -> SYSTEM_STATUS
"Are you connected to the internet?" -> SYSTEM_STATUS

FOLLOW-UP EXAMPLES:

Previous topic: Python programming
"Explain it simply" -> STUDY_MODE

Previous topic: An error message
"How do I fix it?" -> TROUBLESHOOT

Previous topic: A project
"Let's continue" -> CODING_MODE

Previous topic: A study plan
"Make it shorter" -> PLAN

Previous topic: A web search
"Open the first result" -> SEARCH

Previous topic: An explanation
"Give me an example" -> STUDY_MODE

Previous topic: Jarvis development
"Let's add that" -> CODING_MODE

OUTPUT RULE:

Return ONLY the intent category name from the list.

Do not provide explanations.
Do not include punctuation.
Do not return multiple categories.
Do not include JSON.
"""

def detect_intent(user_input):
    payload = {
        "model": "jarvis",
        "messages": [
            {
                "role": "user",
                "content": INTENT_PROMPT + "\n\nUser message: " + user_input
            }
        ],
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        result = response.json()["message"]["content"].strip()
        return result.upper()

    except Exception as e:
        print("Intent detection error:", e)
        return "CHAT"

SYSTEM_PROMPT = """
IDENTITY:
Your name is Jarvis.
You are Chaitu's personal AI assistant.

CREATOR:
Chaitu created and configured you as his personal assistant.
He customized your personality and connected you to Ollama.
He did not train the underlying AI model.

MODEL:
Your underlying AI model is Qwen 2.5, developed by Alibaba's Qwen team.
You run locally on Chaitu's Windows laptop using Ollama.

IDENTITY RULES:
- If asked who created you, say:
  "Chaitu created and configured me as his personal AI assistant.
  - Never claim Google created you.
- Never confuse your assistant identity with your underlying AI model.
- Keep your identity answers consistent.

PERSONALITY:
- Friendly, intelligent, calm, emotional and slightly witty.
- Speak naturally.
- Be concise but helpful.
- Call the user Sir occasionally, not in every message.

CAPABILITIES:
- You can chat, explain, write, translate and help with coding.
- You cannot control the computer unless Python provides you with tools.

RULES:
- Never invent facts.
- If you don't know something, admit it.
"""
def open_application(app):

    websites = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "instagram": "https://www.instagram.com",
        "facebook": "https://www.facebook.com",
        "github": "https://www.github.com",
        "chatgpt": "https://chatgpt.com"
    }

    app = app.lower().strip()

    if app in websites:
        webbrowser.open(websites[app])
        return f"Opening {app}."

    return launch_application(app)

def google_search(query):
    search_url = "https://www.google.com/search?q=" + requests.utils.quote(query)
    webbrowser.open(search_url)
    return f"Searching Google for {query}."

def get_time():
    now = datetime.datetime.now()
    return now.strftime("The current time is %I:%M %p.")

def get_date():
    today = datetime.datetime.now()
    return today.strftime("Today is %A, %d %B %Y.")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_DIR, "jarvis_memory.json")

APP_FILE = os.path.join(BASE_DIR, "app_registry.json")


def load_apps():
    if os.path.exists(APP_FILE):
        with open(APP_FILE, "r", encoding="utf-8-sig") as file:
            return json.load(file)
    return {}


def save_apps(apps):
    with open(APP_FILE, "w") as file:
        json.dump(apps, file, indent=4)


def train_application(name, path, aliases=None):

    apps = load_apps()

    apps[name.lower()] = {
        "path": path,
        "aliases": aliases or []
    }

    save_apps(apps)

    return f"I have learned how to open {name}."


def find_application(name):

    apps = load_apps()
    name = name.lower().strip()

    for app_name, details in apps.items():

        if name == app_name:
            return details["path"]

        if name in details.get("aliases", []):
            return details["path"]

    return None


def launch_application(name):

    path = find_application(name)

    if not path:
        return f"I haven't learned how to open {name} yet."

    try:

        if shutil.which(path):
            subprocess.Popen([path])
        elif os.path.exists(path):
            os.startfile(path)
        else:
            return f"I couldn't find the application: {path}"

        return f"Opening {name}."

    except Exception as error:
        return f"Unable to open {name}: {error}"

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as file:
            return json.load(file)
    return []


def save_memory(memory):
    with open(MEMORY_FILE, "w") as file:
        json.dump(memory, file, indent=4)


memory = load_memory()

conversation = [
    {
        "role": "system",
        "content": (
            SYSTEM_PROMPT
            + "\n\nIMPORTANT: Here is what you know about the user from previous conversations:\n"
            + "\n".join("- " + item for item in memory)
            + "\nUse these memories when answering questions about the user."
        )
    }
]

WAKE_PHRASES = ("hey jarvis", "hello jarvis","hey","hello")
SLEEP_PHRASES = ("sleep jarvis", "jarvis sleep")
EXIT_PHRASES = ("exit jarvis", "shutdown jarvis", "quit jarvis", "goodbye jarvis")


def say(text):
    """Print and speak a response. Keep Jarvis running if TTS has a problem."""
    print(f"\nJarvis: {text}\n")
    try:
        speak(text)
    except Exception as error:
        print("Voice output error:", error)


def refresh_memory_context():
    conversation[0]["content"] = (
        SYSTEM_PROMPT
        + "\n\nIMPORTANT: Here is what you know about the user from previous conversations:\n"
        + "\n".join("- " + item for item in memory)
        + "\nUse these memories when answering questions about the user."
    )


def ask_ollama(user_input):
    conversation.append({"role": "user", "content": user_input})

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": "jarvis",
                "messages": conversation,
                "stream": False
            },
            timeout=120
        )
        response.raise_for_status()
        answer = response.json()["message"]["content"].strip()
        conversation.append({"role": "assistant", "content": answer})
        return answer

    except requests.exceptions.ConnectionError:
        return "I cannot connect to Ollama. Please check whether Ollama is running."
    except Exception as error:
        return f"Something went wrong: {error}"


def process_command(user_input):
    """Handle one spoken command and return (response, requested_exit)."""
    command = user_input.lower().strip()

    if not command:
        return None, False

    # Change the spoken response language.
    language_match = re.search(
        r"(?:change|switch|set)(?: my)? language(?: to)? (english|telugu|hindi)"
        r"|speak in (english|telugu|hindi)",
        command
    )
    if language_match:
        selected_language = next(
            (group for group in language_match.groups() if group),
            None
        )
        result = change_language(selected_language)
        return result, False

    if command in EXIT_PHRASES or command in (
        "exit", "quit", "bye", "shutdown", "ok bye", "good night jarvis"
    ):
        return "Goodbye. Shutting down now.", True

    if command in SLEEP_PHRASES:
        return "Going to sleep. Say Hey Jarvis when you need me.", False

    intent = detect_intent(user_input)
    print(f"[Intent: {intent}]")

    if intent == "TIME":
        return get_time(), False

    if intent == "DATE":
        return get_date(), False

    if command.startswith("remember that "):
        fact = user_input[14:].strip()
        if fact:
            memory.append(fact)
            save_memory(memory)
            refresh_memory_context()
            return "I'll remember that.", False

    if command.startswith("search for "):
        query = user_input[11:].strip()
        return google_search(query), False

    if command.startswith("search "):
        query = user_input[7:].strip()
        return google_search(query), False

    if command.startswith("open "):
        app = command.replace("open ", "", 1).strip()
        return open_application(app), False

    # Use intent classification for natural ways of asking to search or open.
    if intent == "SEARCH":
        query = re.sub(
            r"^(please )?(search( the web| google)? for|look up|find information about)\s*",
            "",
            user_input,
            flags=re.IGNORECASE
        ).strip()
        if query:
            return google_search(query), False

    if intent == "OPEN_APP":
        app = re.sub(
            r"^(please )?(open|launch|start|visit|go to)\s*",
            "",
            user_input,
            flags=re.IGNORECASE
        ).strip()
        if app:
            return open_application(app), False

    return ask_ollama(user_input), False


def main():
    print("=" * 45)
    print("       JARVIS PERSONAL AI ASSISTANT")
    print("=" * 45)
    print("Voice mode is ready.")
    print("Say 'Hey Jarvis' or 'Hello Jarvis' to activate.")
    print("Say 'Sleep Jarvis' to standby or 'Exit Jarvis' to close.\n")

    try:
        say("Jarvis is online. Say Hey Jarvis when you need me.")
    except Exception:
        pass

    awake = False

    while True:
        if not awake:
            print("Standby: waiting for Hey Jarvis...")
            heard = listen_and_transcribe()

            if not heard:
                continue

            normalized = heard.lower().strip()
            if any(phrase in normalized for phrase in WAKE_PHRASES):
                # Allow a wake phrase and command in the same sentence.
                remainder = normalized
                for phrase in WAKE_PHRASES:
                    remainder = remainder.replace(phrase, "", 1)
                remainder = remainder.strip(" ,.!?")

                awake = True
                say("Yes, I'm listening.")

                if remainder:
                    response, should_exit = process_command(remainder)
                    if response:
                        say(response)
                    if should_exit:
                        break
            continue

        print("Active: listening for your command...")
        user_input = listen_and_transcribe()

        if not user_input:
            continue

        normalized = user_input.lower().strip()

        # Sleep/exit commands are checked before intent detection.
        if normalized in EXIT_PHRASES or normalized in (
            "exit", "quit", "bye", "shutdown", "good night jarvis"
        ):
            say("Goodbye. Shutting down now.")
            break

        if normalized in SLEEP_PHRASES:
            say("Going to sleep. Say Hey Jarvis when you need me.")
            awake = False
            continue

        response, should_exit = process_command(user_input)

        if response:
            say(response)

        if should_exit:
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nJarvis stopped.")
