import os
import json
import time
import threading
import datetime
import webbrowser
import smtplib

import requests
import speech_recognition as sr
import pyttsx3
import wikipedia

from email.message import EmailMessage
from dotenv import load_dotenv


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()

WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")


# ============================================================
# INITIALIZE COMPONENTS
# ============================================================

recognizer = sr.Recognizer()
engine = pyttsx3.init()

# Voice settings
engine.setProperty("rate", 170)
engine.setProperty("volume", 1.0)

CUSTOM_COMMANDS_FILE = "custom_commands.json"


# ============================================================
# TEXT TO SPEECH
# ============================================================

def speak(text):
    """
    Convert text into speech and print it on the screen.
    """

    print(f"Assistant: {text}")

    engine.say(text)
    engine.runAndWait()


# ============================================================
# VOICE INPUT
# ============================================================

def listen():
    """
    Capture voice from microphone and convert it into text.
    """

    with sr.Microphone() as source:

        print("\nListening...")

        try:
            # Adjust according to background noise
            recognizer.adjust_for_ambient_noise(
                source,
                duration=0.5
            )

            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=10
            )

            print("Recognizing...")

            command = recognizer.recognize_google(audio)

            print(f"You: {command}")

            return command.lower().strip()

        except sr.WaitTimeoutError:

            speak("I didn't hear anything. Please try again.")
            return ""

        except sr.UnknownValueError:

            speak(
                "Sorry, I couldn't understand what you said. "
                "Please repeat."
            )

            return ""

        except sr.RequestError:

            speak(
                "The speech recognition service is currently unavailable."
            )

            return ""

        except Exception as error:

            print("Microphone error:", error)

            speak(
                "There was a problem with the microphone."
            )

            return ""


# ============================================================
# CURRENT TIME
# ============================================================

def tell_time():

    current_time = datetime.datetime.now().strftime(
        "%I:%M %p"
    )

    speak(
        f"The current time is {current_time}."
    )


# ============================================================
# CURRENT DATE
# ============================================================

def tell_date():

    current_date = datetime.datetime.now().strftime(
        "%A, %d %B %Y"
    )

    speak(
        f"Today is {current_date}."
    )


# ============================================================
# WEB SEARCH
# ============================================================

def web_search(query):

    query = query.strip()

    if not query:

        speak(
            "Please tell me what you want to search for."
        )

        return

    speak(
        f"Searching the web for {query}."
    )

    url = (
        "https://www.google.com/search?q="
        + query.replace(" ", "+")
    )

    webbrowser.open(url)


# ============================================================
# WEATHER
# ============================================================

def get_weather(city):

    if not WEATHER_API_KEY:

        speak(
            "Weather API key is not configured."
        )

        return

    url = (
        "https://api.openweathermap.org/data/2.5/weather"
    )

    params = {
        "q": city,
        "appid": WEATHER_API_KEY,
        "units": "metric"
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=10
        )

        if response.status_code != 200:

            speak(
                "I couldn't find weather information "
                f"for {city}."
            )

            return

        data = response.json()

        temperature = data["main"]["temp"]

        feels_like = data["main"]["feels_like"]

        humidity = data["main"]["humidity"]

        description = data["weather"][0]["description"]

        speak(
            f"The weather in {city} is {description}. "
            f"The temperature is {temperature} degrees Celsius. "
            f"It feels like {feels_like} degrees. "
            f"Humidity is {humidity} percent."
        )

    except requests.exceptions.RequestException:

        speak(
            "I couldn't connect to the weather service."
        )

    except Exception as error:

        print("Weather error:", error)

        speak(
            "Something went wrong while getting the weather."
        )


# ============================================================
# WIKIPEDIA / GENERAL KNOWLEDGE
# ============================================================

def answer_question(query):

    query = query.strip()

    if not query:

        speak(
            "Please tell me your question."
        )

        return

    try:

        wikipedia.set_lang("en")

        result = wikipedia.summary(
            query,
            sentences=2,
            auto_suggest=True
        )

        speak(result)

    except wikipedia.exceptions.DisambiguationError as error:

        options = error.options[:3]

        speak(
            "There are multiple results. "
            "Some possibilities are "
            + ", ".join(options)
        )

    except wikipedia.exceptions.PageError:

        speak(
            "I couldn't find an answer for that question."
        )

    except Exception as error:

        print("Wikipedia error:", error)

        speak(
            "I couldn't retrieve the information."
        )


# ============================================================
# SEND EMAIL
# ============================================================

def send_email():

    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:

        speak(
            "Email configuration is missing. "
            "Please configure the email credentials in the environment file."
        )

        return

    speak(
        "Who should receive the email?"
    )

    recipient = listen()

    if not recipient:

        return

    speak(
        "What is the subject?"
    )

    subject = listen()

    if not subject:

        return

    speak(
        "What should I write in the email?"
    )

    body = listen()

    if not body:

        return

    # --------------------------------------------------------
    # IMPORTANT:
    # Replace this mapping with your test email address.
    # --------------------------------------------------------

    recipient_email = input(
        f"\nEnter email address for '{recipient}': "
    )

    if not recipient_email:

        speak(
            "No email address was provided."
        )

        return

    message = EmailMessage()

    message["From"] = EMAIL_ADDRESS
    message["To"] = recipient_email
    message["Subject"] = subject

    message.set_content(body)

    try:

        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465
        ) as server:

            server.login(
                EMAIL_ADDRESS,
                EMAIL_PASSWORD
            )

            server.send_message(message)

        speak(
            "The email was sent successfully."
        )

    except smtplib.SMTPAuthenticationError:

        speak(
            "Email authentication failed. "
            "Check your email and app password."
        )

    except Exception as error:

        print("Email error:", error)

        speak(
            "I couldn't send the email."
        )


# ============================================================
# REMINDER
# ============================================================

def reminder_worker(seconds, message):

    time.sleep(seconds)

    speak(
        f"Reminder: {message}"
    )

    # Audible beep on Windows
    try:

        import winsound

        for _ in range(3):

            winsound.Beep(
                1000,
                500
            )

    except Exception:

        pass


def set_reminder():

    speak(
        "How many seconds should I wait?"
    )

    duration_text = listen()

    if not duration_text:

        return

    # Extract numeric value
    numbers = [
        word for word in duration_text.split()
        if word.isdigit()
    ]

    if not numbers:

        speak(
            "Please provide the duration in seconds."
        )

        return

    seconds = int(numbers[0])

    speak(
        "What should I remind you about?"
    )

    message = listen()

    if not message:

        return

    thread = threading.Thread(
        target=reminder_worker,
        args=(seconds, message),
        daemon=True
    )

    thread.start()

    speak(
        f"I will remind you in {seconds} seconds."
    )


# ============================================================
# CUSTOM COMMANDS
# ============================================================

def load_custom_commands():

    if not os.path.exists(
        CUSTOM_COMMANDS_FILE
    ):

        return {}

    try:

        with open(
            CUSTOM_COMMANDS_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except Exception as error:

        print(
            "Custom command error:",
            error
        )

        return {}


def execute_custom_command(command):

    commands = load_custom_commands()

    for trigger, action in commands.items():

        if trigger.lower() in command:

            response = action.get(
                "response",
                "Executing custom command."
            )

            speak(response)

            url = action.get("url")

            if url:

                webbrowser.open(url)

            return True

    return False


# ============================================================
# INTENT DETECTION
# ============================================================

def detect_intent(command):

    """
    Lightweight NLP-style intent detection.

    Instead of relying on one exact command,
    the assistant identifies the user's intent
    from multiple possible phrases.
    """

    command = command.lower()

    # Greeting
    if any(word in command for word in [
        "hello",
        "hi",
        "hey",
        "good morning",
        "good afternoon",
        "good evening"
    ]):

        return "greeting"

    # Time
    if any(phrase in command for phrase in [
        "what time",
        "current time",
        "tell me the time",
        "time now"
    ]):

        return "time"

    # Date
    if any(phrase in command for phrase in [
        "today's date",
        "what date",
        "current date",
        "which day is today",
        "today"
    ]):

        return "date"

    # Search
    if any(phrase in command for phrase in [
        "search for",
        "search",
        "look up",
        "google"
    ]):

        return "search"

    # Weather
    if any(phrase in command for phrase in [
        "weather",
        "temperature",
        "forecast",
        "how hot",
        "how cold"
    ]):

        return "weather"

    # Email
    if any(phrase in command for phrase in [
        "send email",
        "send an email",
        "email someone",
        "send mail"
    ]):

        return "email"

    # Reminder
    if any(phrase in command for phrase in [
        "remind me",
        "set reminder",
        "set a reminder",
        "reminder"
    ]):

        return "reminder"

    # General knowledge
    if any(phrase in command for phrase in [
        "who is",
        "what is",
        "what are",
        "tell me about",
        "explain"
    ]):

        return "knowledge"

    # Exit
    if any(word in command.split() for word in [
        "exit",
        "quit",
        "stop",
        "goodbye"
    ]):

        return "exit"

    return "unknown"


# ============================================================
# EXTRACT SEARCH QUERY
# ============================================================

def extract_search_query(command):

    prefixes = [
        "search for",
        "search",
        "look up",
        "google"
    ]

    for prefix in prefixes:

        if prefix in command:

            return command.replace(
                prefix,
                "",
                1
            ).strip()

    return command


# ============================================================
# EXTRACT CITY
# ============================================================

def extract_city(command):

    phrases = [
        "weather in",
        "temperature in",
        "forecast in"
    ]

    for phrase in phrases:

        if phrase in command:

            city = command.split(
                phrase,
                1
            )[1].strip()

            return city

    return None


# ============================================================
# EXTRACT KNOWLEDGE QUERY
# ============================================================

def extract_knowledge_query(command):

    prefixes = [
        "who is",
        "what is",
        "what are",
        "tell me about",
        "explain"
    ]

    for prefix in prefixes:

        if command.startswith(prefix):

            return command.replace(
                prefix,
                "",
                1
            ).strip()

    return command


# ============================================================
# PROCESS COMMAND
# ============================================================

def process_command(command):

    if not command:

        return True

    # --------------------------------------------------------
    # CUSTOM COMMANDS
    # --------------------------------------------------------

    if execute_custom_command(command):

        return True

    # --------------------------------------------------------
    # INTENT DETECTION
    # --------------------------------------------------------

    intent = detect_intent(command)

    print(
        f"Detected Intent: {intent}"
    )

    # --------------------------------------------------------
    # GREETING
    # --------------------------------------------------------

    if intent == "greeting":

        speak(
            "Hello! How can I help you today?"
        )

    # --------------------------------------------------------
    # TIME
    # --------------------------------------------------------

    elif intent == "time":

        tell_time()

    # --------------------------------------------------------
    # DATE
    # --------------------------------------------------------

    elif intent == "date":

        tell_date()

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    elif intent == "search":

        query = extract_search_query(
            command
        )

        web_search(query)

    # --------------------------------------------------------
    # WEATHER
    # --------------------------------------------------------

    elif intent == "weather":

        city = extract_city(
            command
        )

        if not city:

            speak(
                "Which city do you want the weather for?"
            )

            city = listen()

        if city:

            get_weather(city)

    # --------------------------------------------------------
    # EMAIL
    # --------------------------------------------------------

    elif intent == "email":

        send_email()

    # --------------------------------------------------------
    # REMINDER
    # --------------------------------------------------------

    elif intent == "reminder":

        set_reminder()

    # --------------------------------------------------------
    # GENERAL KNOWLEDGE
    # --------------------------------------------------------

    elif intent == "knowledge":

        query = extract_knowledge_query(
            command
        )

        answer_question(query)

    # --------------------------------------------------------
    # EXIT
    # --------------------------------------------------------

    elif intent == "exit":

        speak(
            "Goodbye! Have a great day."
        )

        return False

    # --------------------------------------------------------
    # UNKNOWN COMMAND
    # --------------------------------------------------------

    else:

        speak(
            "I didn't understand that command. "
            "You can ask me about the time, date, weather, "
            "web search, reminders, email, or general knowledge."
        )

    return True


# ============================================================
# MAIN
# ============================================================

def main():

    speak(
        "Voice assistant started."
    )

    speak(
        "How can I help you?"
    )

    running = True

    while running:

        command = listen()

        running = process_command(
            command
        )


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()