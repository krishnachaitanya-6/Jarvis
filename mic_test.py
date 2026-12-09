import speech_recognition as sr

recognizer = sr.Recognizer()

with sr.Microphone() as source:
    print("Jarvis: Listening... Speak now!")
    recognizer.adjust_for_ambient_noise(source, duration=1)
    audio = recognizer.listen(source)

try:
    print("Jarvis: Recognizing...")
    text = recognizer.recognize_google(audio)
    print("You:", text)

except sr.UnknownValueError:
    print("Jarvis: Sorry, I couldn't understand.")

except sr.RequestError:
    print("Jarvis: Speech recognition service unavailable.")