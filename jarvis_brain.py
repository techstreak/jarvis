import os
import json
import time
import queue
import subprocess
from dataclasses import dataclass
from typing import Dict, Any, List, Optional

import pyautogui
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options as ChromeOptions

import pyttsx3
from gemini_client import get_gemini_response

from config import (
    CHROME_EXECUTABLE_PATH,
    CHROME_USER_DATA_DIR,
    DEFAULT_CHROME_PROFILE,
    SELENIUM_HEADLESS,
    SELENIUM_START_MAXIMIZED,
    SELENIUM_DETACH,
    EDGE_EXECUTABLE_PATH,
    EDGE_USER_DATA_DIR,
    DEFAULT_EDGE_PROFILE,
    WELCOME_MESSAGE
)

# -----------------------------
# Utilities
# -----------------------------

def load_commands() -> Dict[str, Any]:
    try:
        with open("commands.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

# -----------------------------
# Automation Engine
# -----------------------------

class AutomationEngine:
    def __init__(self, output_queue):
        self.output_queue = output_queue
        self._selenium_driver = None
        # Remove engine initialization from __init__
        self.tts_engine = None 
        self.log("TTS engine initialization will be handled before each speak call for stability.")

    def speak(self, text: str):
        # NEW: Re-initialize the engine for every speak call
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            if not voices:
                self.log("[TTS ERROR] No TTS voices found. Cannot speak.")
                return

            # You can optionally set voice properties here if you want to.
            # For example, to change the voice:
            # engine.setProperty('voice', voices[1].id)
            
            engine.say(text)
            engine.runAndWait()
            # NEW: Stop the engine explicitly to release resources
            engine.stop()
        except Exception as e:
            self.log(f"[TTS ERROR] Failed to speak: {e}")

    def process_text_and_speak(self, text: str):
        self.log(text)
        self.speak(text.replace("J.A.R.V.I.S.: ", ""))

    def _ensure_driver(self):
        if self._selenium_driver is not None:
            return self._selenium_driver
        chrome_options = ChromeOptions()
        if SELENIUM_HEADLESS:
            chrome_options.add_argument("--headless=new")
        if SELENIUM_START_MAXIMIZED:
            chrome_options.add_argument("--start-maximized")
        if SELENIUM_DETACH:
            chrome_options.add_experimental_option("detach", True)
        if os.path.exists(CHROME_EXECUTABLE_PATH):
            chrome_options.binary_location = CHROME_EXECUTable_PATH
        self._selenium_driver = webdriver.Chrome(options=chrome_options)
        self.process_text_and_speak("Selenium driver ready.")
        return self._selenium_driver

    def web_open(self, url: str):
        drv = self._ensure_driver()
        drv.get(url)
        self.process_text_and_speak(f"Opened URL: {url}")

    def web_click(self, by: By, selector: str, timeout: int = 20):
        drv = self._ensure_driver()
        self.process_text_and_speak("Clicking now.")
        el = WebDriverWait(drv, timeout).until(EC.element_to_be_clickable((by, selector)))
        el.click()
        self.process_text_and_speak(f"Clicked element: {selector}")

    def web_type(self, by: By, selector: str, text: str, submit: bool = False, clear: bool = True, timeout: int = 20):
        drv = self._ensure_driver()
        self.process_text_and_speak("Typing now.")
        el = WebDriverWait(drv, timeout).until(EC.visibility_of_element_located((by, selector)))
        if clear:
            el.clear()
        el.send_keys(text)
        if submit:
            from selenium.webdriver.common.keys import Keys
            el.send_keys(Keys.ENTER)
        self.process_text_and_speak(f"Typed into {selector}: '{text}'")

    def ui_move_click(self, x: int, y: int):
        pyautogui.moveTo(x, y, duration=0.25)
        pyautogui.click()
        #self.process_text_and_speak(f"Clicked at ({x},{y})")
    
    def ui_type(self, text: str):
        pyautogui.write(text, interval=0.1)
        self.process_text_and_speak(f"Typed: '{text}'")

    def open_app(self, target_app: str):
        try:
            subprocess.Popen(target_app, shell=True)
            self.process_text_and_speak(f"Launched app: {target_app}")
        except Exception as e:
            self.process_text_and_speak(f"[ERROR] Failed to open app '{target_app}': {e}")

    def open_url_with_profile(self, url: str, profile: Optional[str] = None):
        profile = profile or DEFAULT_CHROME_PROFILE
        try:
            cmd = [
                CHROME_EXECUTABLE_PATH,
                f"--user-data-dir={CHROME_USER_DATA_DIR}",
                f"--profile-directory={profile}",
                url,
            ]
            subprocess.Popen(cmd)
            self.process_text_and_speak("Opening browser now.")
        except Exception as e:
            self.process_text_and_speak(f"[ERROR] Chrome launch failed: {e}")

    def open_url_with_edge_profile(self, url: str, profile: Optional[str] = None):
        profile = profile or DEFAULT_EDGE_PROFILE
        try:
            cmd = [
                EDGE_EXECUTABLE_PATH,
                f"--user-data-dir={EDGE_USER_DATA_DIR}",
                f"--profile-directory={profile}",
                url,
            ]
            subprocess.Popen(cmd)
            self.process_text_and_speak(f"Edge launched with profile '{profile}' → {url}")
        except Exception as e:
            self.process_text_and_speak(f"[ERROR] Edge launch failed: {e}")

    def log(self, msg: str):
        print(msg)
        try:
            self.output_queue.put(msg)
        except Exception:
            pass

# -----------------------------
# Workflows
# -----------------------------

class Workflows:
    def __init__(self, engine: AutomationEngine):
        self.engine = engine

    def open_onecognizant(self, url: str, profile_name: Optional[str] = None):
        self.engine.open_url_with_profile(url, profile_name)

    def github_search(self, query: str):
        self.engine.web_open("https://github.com/")
        try:
            self.engine.web_click(By.CSS_SELECTOR, "button[aria-label='Toggle navigation']")
        except Exception:
            pass
        self.engine.web_type(By.NAME, "q", query, submit=True)

    def timesheet_workflow(self, url: str, profile_name: Optional[str] = None):
        self.engine.open_url_with_profile(url, profile_name)
        self.engine.process_text_and_speak("Please make sure the OneCognizant window is active. Clicking the search box in 5 seconds...")
        time.sleep(5)
        try:
            search_bar_x = 1082
            search_bar_y = 316
            self.engine.ui_move_click(search_bar_x, search_bar_y)
            self.engine.process_text_and_speak("Clicked the search bar using coordinates.")
            time.sleep(1) 
            self.engine.ui_type('Submit Timesheet')
            pyautogui.press('enter')
            self.engine.process_text_and_speak("Typed 'Submit Timesheet' and initiated search.")
        except Exception as e:
            self.engine.process_text_and_speak(f"An error occurred during timesheet workflow: {e}")

    def tru_time_workflow(self, url: str, profile_name: Optional[str] = None):
        self.engine.open_url_with_profile(url, profile_name)
        self.engine.process_text_and_speak("Please make sure the OneCognizant window is active. Clicking the search box in 5 seconds...")
        time.sleep(5)
        try:
            search_bar_x = 1082
            search_bar_y = 316
            self.engine.ui_move_click(search_bar_x, search_bar_y)
            self.engine.process_text_and_speak("Clicked the search bar using coordinates.")
            time.sleep(1) 
            self.engine.ui_type('TruTime')
            pyautogui.press('enter')
            self.engine.process_text_and_speak("Typed 'TruTime' and initiated search.")
        except Exception as e:
            self.engine.process_text_and_speak(f"An error occurred during tru time workflow: {e}")

    def my_work_day(self, url: str, profile_name: Optional[str] = None):
        self.engine.process_text_and_speak("Opening my work day applications...")
        
        teams_path = r"C:\\Users\\YOUR_USER\\AppData\\Local\\Microsoft\\Teams\\current\\Teams.exe"
        self.engine.open_app(teams_path)
        self.engine.process_text_and_speak("Opened Teams.")
        time.sleep(15) 
        
        outlook_path = r"C:\\Program Files\\Microsoft Office\\root\\Office16\\OUTLOOK.EXE"
        self.engine.open_app(outlook_path)
        self.engine.process_text_and_speak("Opened Outlook.")
        time.sleep(15) 
        
        self.engine.open_url_with_profile(url, profile_name)
        self.engine.process_text_and_speak("Opened OneCognizant.")
        
        self.engine.process_text_and_speak("Work day setup complete.")

    def open_sailpoint_workflow(self, url: str, profile_name: Optional[str] = None):
        self.engine.process_text_and_speak("Starting SailPoint workflow...")
        
        tomcat_lnk_path = r"C:\Users\2435091\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Apache Tomcat 9.0 Tomcat9\Configure Tomcat.lnk"
        self.engine.open_app(tomcat_lnk_path)
        self.engine.process_text_and_speak("Opened 'Configure Tomcat' shortcut.")
        time.sleep(5) 
        
        start_button_x = 698
        start_button_y = 656
        self.engine.ui_move_click(start_button_x, start_button_y)
        self.engine.process_text_and_speak("Clicked the start button in Tomcat.")
        time.sleep(15) 
        
        self.engine.open_url_with_edge_profile(url, profile_name)
        self.engine.process_text_and_speak(f"Opened URL: {url}")
        time.sleep(5) 
        
        signin_button_x = 995
        signin_button_y = 830
        self.engine.ui_move_click(signin_button_x, signin_button_y)
        self.engine.process_text_and_speak("Clicked the Sign In button.")
        
        self.engine.process_text_and_speak("SailPoint workflow complete.")

# -----------------------------
# Command Router (text and voice)
# -----------------------------

@dataclass
class Command:
    phrase: str
    data: Dict[str, Any]

class CommandRouter:
    def __init__(self, output_queue):
        self.output_queue = output_queue
        self.commands_map: Dict[str, Command] = {}
        self.ordered_phrases: List[str] = []
        self.engine = AutomationEngine(output_queue)
        self.workflows = Workflows(self.engine)
        self.reload()

    def reload(self):
        self.commands_map.clear()
        self.ordered_phrases.clear()
        raw = load_commands()
        for phrase, data in raw.items():
            self.commands_map[phrase] = Command(phrase, data)
            self.ordered_phrases.append(phrase)

    def list_menu(self) -> str:
        lines = []
        for idx, phrase in enumerate(self.ordered_phrases, start=1):
            lines.append(f"{idx}: {phrase}")
        return "\n".join(lines)

    def handle(self, command_text: str):
        if not command_text:
            return
        
        text = command_text.strip().lower()

        # Check for pre-defined commands first
        if text.isdigit():
            n = int(text)
            if 1 <= n <= len(self.ordered_phrases):
                phrase = self.ordered_phrases[n - 1]
                return self._execute(phrase)
            else:
                self.engine.process_text_and_speak("Invalid menu number.")
                return
        
        if text in self.commands_map:
            return self._execute(text)
        
        # Handle special commands
        if text in ("help", "menu", "list"):
            self.output_queue.put({"type": "menu_list", "payload": self.list_menu()})
            return
        
        if text == "reload":
            self.reload()
            self.engine.process_text_and_speak("Commands reloaded.")
            return

        # If no command is recognized, use Gemini AI
        #self.engine.process_text_and_speak(f"Thinking...")
        
        # Get response from Gemini
        response = get_gemini_response(command_text)
        if response:
            self.engine.process_text_and_speak(response)
        else:
            self.engine.process_text_and_speak("I'm sorry, I'm having trouble with that right now.")
        

    def _execute(self, phrase: str):
        cmd = self.commands_map.get(phrase)
        if not cmd:
            self.engine.process_text_and_speak("Command not found.")
            return
        data = cmd.data or {}
        action = data.get("action")
        self.engine.process_text_and_speak(f"Executing {phrase} workflow.")
        if action == "open_url":
            self.engine.web_open(data.get("url", ""))
        elif action == "open_app":
            self.engine.open_app(data.get("target_app", ""))
        elif action == "workflow":
            target = data.get("target")
            if hasattr(self.workflows, target):
                fn = getattr(self.workflows, target)
                kwargs = {}
                for key in ("url", "profile_name"):
                    if key in data:
                        kwargs[key] = data[key]
                if isinstance(data.get("args"), dict):
                    kwargs.update(data["args"])
                fn(**kwargs)
            else:
                self.engine.process_text_and_speak(f"Unknown workflow: {target}")
        else:
            self.engine.process_text_and_speak(f"No/unknown action for '{phrase}'.")

    def _log(self, msg: str):
        try:
            self.output_queue.put(f"J.A.R.V.I.S.: {msg}")
        except Exception:
            pass

# -----------------------------
# Entry point used by main.py (brain process)
# -----------------------------

def run_brain(command_queue, output_queue):
    router = CommandRouter(output_queue)
    router.engine.speak(WELCOME_MESSAGE)
    output_queue.put({"type": "status_update", "payload": WELCOME_MESSAGE})
    
    try:
        while True:
            try:
                item = command_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if isinstance(item, str) and item == "__quit__":
                self.engine.process_text_and_speak("Shutting down. Goodbye!")
                break
            if isinstance(item, dict):
                if item.get("type") == "text_command":
                    router.handle(item.get("payload", ""))
                elif item.get("type") == "voice_command":
                    router.handle(item.get("payload", ""))
            elif isinstance(item, str):
                router.handle(item)
    except KeyboardInterrupt:
        pass