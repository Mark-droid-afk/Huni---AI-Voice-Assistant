import sys

def run(assistant, speech):
    wake = "--wake" in sys.argv
    print("Say 'hey jarvis'." if wake else "Press Enter to talk, or type a message. 'quit' exits.")
    while True:
        try:
            if wake:
                speech.wait_for_wake_word()
                text = speech.listen()
            else:
                text = input("> ").strip() or speech.listen()
            if text.lower() == "quit":
                break
            if not text:
                continue
            print("You:", text)
            reply = assistant.ask(text)
            print("AI:", reply)
            speech.say(reply)
        except KeyboardInterrupt:
            break
        except Exception as error:
            print("Error:", error)
