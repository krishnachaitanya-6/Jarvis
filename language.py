import asyncio
import edge_tts
import os
import tempfile
import pygame

LANGUAGES = {
    "english": {
        "code": "en",
        "male": "en-IN-PrabhatNeural",
        "female": "en-IN-NeerjaNeural"
    },
    "telugu": {
        "code": "te",
        "male": "te-IN-MohanNeural",
        "female": "te-IN-ShrutiNeural"
    },
    "hindi": {
        "code": "hi",
        "male": "hi-IN-MadhurNeural",
        "female": "hi-IN-SwaraNeural"
    }
}

current_language = "english"
current_gender = "male"


def change_language(language):
    global current_language

    language = language.lower().strip()

    if language in LANGUAGES:
        current_language = language
        return f"Language changed to {language}."

    return "Language not supported."


def change_voice(gender):
    global current_gender

    gender = gender.lower().strip()

    if gender in ["male", "female"]:
        current_gender = gender
        return f"Voice changed to {gender}."

    return "Voice option not supported."


async def speak_async(text):
    voice = LANGUAGES[current_language][current_gender]

    with tempfile.NamedTemporaryFile(
        suffix=".mp3", delete=False
    ) as audio_file:
        audio_path = audio_file.name

    try:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(audio_path)

        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            await asyncio.sleep(0.1)

        pygame.mixer.music.unload()

    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)


def speak(text):
    asyncio.run(speak_async(text))