from language import change_language, change_voice, speak

print("Testing Jarvis multilingual voice...")

change_voice("male")

change_language("english")
speak("Hello! I am Jarvis. English voice is working.")

change_language("telugu")
speak("నమస్కారం! నేను జార్విస్. తెలుగు వాయిస్ పనిచేస్తోంది.")

change_language("hindi")
speak("नमस्ते! मैं जार्विस हूँ। हिंदी आवाज़ काम कर रही है।")

print("Voice test completed.")