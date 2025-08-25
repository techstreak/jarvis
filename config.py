

import os


INITIAL_SIZE = (120, 120)
INITIAL_OPACITY = 0.9
STAY_ON_TOP = True

# --- Voice and AI Configuration ---
# NEW: You must get an API key from https://aistudio.google.com/
GEMINI_API_KEY = "AIzaSyA7F8Yr9MqXSiwNkQ6ChgsJXmm1PsWgw54"
WAKE_WORD = "jarvis"

# NEW: Custom startup message
WELCOME_MESSAGE = "Welcome back, x. All systems are online and ready."

# --- Chrome / Automation Configuration ---
# Update these to your system if needed
CHROME_EXECUTABLE_PATH = r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
CHROME_USER_DATA_DIR = r"C:\\Users\\YOUR_USER\\AppData\\Local\\Google\\Chrome\\User Data"
DEFAULT_CHROME_PROFILE = "Default" 

# --- Edge / Automation Configuration ---
EDGE_EXECUTABLE_PATH = r"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"
EDGE_USER_DATA_DIR = r"C:\\Users\\2435091\\AppData\\Local\\Microsoft\\Edge\\User Data"
DEFAULT_EDGE_PROFILE = "Default"


# Selenium session options
SELENIUM_HEADLESS = False
SELENIUM_START_MAXIMIZED = True
SELENIUM_DETACH = True
