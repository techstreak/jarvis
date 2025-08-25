import google.generativeai as genai
from config import GEMINI_API_KEY

def get_gemini_response(prompt: str) -> str:
    """Sends a prompt to the Gemini API and returns the response."""
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY":
        return "I'm sorry, my Gemini API key is not configured. Please add a valid key to the config file."
    
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"An error occurred while contacting Gemini: {e}. Please check your internet connection and API key."

if __name__ == '__main__':
    # Example usage
    question = "Who is the CEO of Google?"
    print(f"Asking Gemini: '{question}'")
    answer = get_gemini_response(question)
    print(f"Gemini responded: {answer}")