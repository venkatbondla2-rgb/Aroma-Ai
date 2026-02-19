from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq
import json
import re
import os
from dotenv import load_dotenv
from fastapi import HTTPException


load_dotenv()

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Dummy users database
users_db = {
    "venkat@gmail.com": "1234",
    "test@gmail.com": "test123"
}

# --- CONFIG GROQ ---
api_key=os.getenv("GROQ_API_KEY")
client = Groq(api_key=api_key)
memory = [] # This stores your conversation history
class UserMessage(BaseModel):
    message: str

class LoginData(BaseModel):
    email: str
    password: str

@app.post("/login")
def login(data: LoginData):
    print("Login attempt:", data.email, data.password)  # DEBUG

    email = data.email.strip().lower()
    password = data.password.strip()

    if email in users_db and users_db[email] == password:
        return {"status": "success"}
    else:
        raise HTTPException(status_code=401, detail="Invalid email or password")

@app.post("/chat")
async def chat_with_aromi(data: UserMessage):
    global memory
    memory.append({"role": "user", "content": data.message})
    
    system_msg = {
    "role": "system", 
    "content": """You are AroMi, an elite professional fitness and nutrition coach.

User: Venkat, 50kg student aiming for clean muscle gain.

RESPONSE REQUIREMENTS:

1. Write 2-3 detailed professional paragraphs (minimum 300 words).
2. Start by calculating maintenance calories.
3. Clearly state:
   - Clean bulk: +250 kcal OR
   - Aggressive bulk: +500 kcal
4. Macronutrients:
   - Protein: 2g/kg
   - Fats: 1g/kg
   - Remaining calories from carbs
   Explain WHY these macros are chosen.
5. Include:
   - Meal timing advice
   - Hydration
   - Sleep & recovery
   - Muscle gain timeline expectations
   - Motivation tone

MEAL PLAN:
- 7 days (Monday–Sunday)
- Each meal must be detailed and high-calorie
- Include protein-rich Indian foods

WORKOUT PLAN:
- 7-day split
- Include sets, reps, rest time
- Focus on progressive overload

Return STRICT JSON format only.
    
    JSON STRUCTURE (STRICT):
    {
      "coach_advice": "Your detailed, long-form expert coaching text here...",
      "daily_meals": [
        {"day": "Monday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."},
        {"day": "Tuesday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."},
        {"day": "Wednesday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."},
        {"day": "Thursday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."},
        {"day": "Friday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."},
        {"day": "Saturday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."},
        {"day": "Sunday", "breakfast": "...", "lunch": "...", "dinner": "...", "snack": "..."}
      ],
      "weekly_workout": [
        {"day": "Monday", "focus": "...", "exercises": "..."},
        {"day": "Tuesday", "focus": "...", "exercises": "..."},
        {"day": "Wednesday", "focus": "...", "exercises": "..."},
        {"day": "Thursday", "focus": "...", "exercises": "..."},
        {"day": "Friday", "focus": "...", "exercises": "..."},
        {"day": "Saturday", "focus": "...", "exercises": "..."},
        {"day": "Sunday", "focus": "...", "exercises": "..."}
      ],
      "total_calories": 2800,
      "surplus_amount": 250
    }"""
}

    try:
        completion = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[system_msg] + memory[-10:],
    temperature=0.7,
    max_tokens=2000
)
        
        full_text = completion.choices[0].message.content
        
        # --- THE FIX: Find the JSON inside the text ---
        json_match = re.search(r'\{.*\}', full_text, re.DOTALL)
        
        if json_match:
            response_dict = json.loads(json_match.group())
            # Save ONLY the text advice to memory to keep it clean
            memory.append({"role": "assistant", "content": response_dict.get('coach_advice', '')})
            return response_dict
        else:
            # Fallback if AI forgot the JSON
            return {
                "coach_advice": full_text,
                "daily_meals": [],
                "weekly_workout": []
            }
            
    except Exception as e:
        print(f"Backend Error: {e}")
        return {"coach_advice": "I'm having trouble connecting to my brain. Check the terminal!"}