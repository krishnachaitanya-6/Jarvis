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
