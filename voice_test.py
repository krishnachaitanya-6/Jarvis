import pyttsx3

engine = pyttsx3.init()

engine.setProperty("rate", 165)
engine.setProperty("volume", 1.0)

voices = engine.getProperty("voices")

for index, voice in enumerate(voices):
    print(index, voice.name)

engine.say("Hello Chaitu. I am Jarvis. Voice system is online.")
engine.runAndWait()