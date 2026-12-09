import speech_recognition as sr

recognizer = sr.Recognizer()


def listen_and_transcribe():

    try:
        with sr.Microphone() as source:

            print("\nJARVIS is listening...")

            recognizer.adjust_for_ambient_noise(source, duration=0.5)

            audio = recognizer.listen(
                source,
                timeout=8,
                phrase_time_limit=15
            )

        print("Processing your speech...")

        # Google Speech Recognition
        text = recognizer.recognize_google(audio)

        print("\nRecognized:", text)

        return text

    except sr.WaitTimeoutError:
        print("No speech detected.")
        return None

    except sr.UnknownValueError:
        print("Sorry, I couldn't understand.")
        return None

    except sr.RequestError as e:
        print("Speech recognition service error:", e)
        return None

    except Exception as e:
        print("Error:", e)
        return None


if __name__ == "__main__":

    print("\nJARVIS Speech Recognition Test")
    print("Press CTRL+C to stop.")

    try:
        while True:
            listen_and_transcribe()

    except KeyboardInterrupt:
        print("\nSpeech recognition stopped.")