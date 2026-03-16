import json
import re
import uuid
import asyncio
import os
from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.genai import types
from google import genai
from google.genai import errors

def test_api_connection(api_key: str):
    """Pings the Gemini API to verify the key is valid before starting the game."""
    if not api_key:
        return False, "No API key provided."
    
    # Temporarily set the environment variable
    os.environ["GOOGLE_API_KEY"] = api_key
    
    try:
        # Initialize the raw client to test authentication
        client = genai.Client(api_key=api_key)
        # Attempt a tiny, fast generation
        client.models.generate_content(
            model='gemini-2.5-flash', 
            contents='Respond with the word "OK"'
        )
        return True, "Connection successful!"
    except errors.APIError as e:
        return False, f"API Error: {e.message}"
    except Exception as e:
        return False, f"Unexpected Error: {str(e)}"

def extract_json(text: str):
    """Robustly extracts a JSON object from a string, ignoring markdown and filler."""
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return None

def run_agent_sync(runner, prompt: str) -> str:
    """Runs the ADK agent synchronously, handling dynamic session creation."""
    content = types.Content(role='user', parts=[types.Part.from_text(text=prompt)])
    response_text = ""
    
    # Generate a completely unique session ID for this single turn
    turn_session_id = str(uuid.uuid4())
    
    # Explicitly create the session first to satisfy ADK's strict memory manager
    app_name = getattr(runner, 'app_name', 'pokemon_battle_app')
    asyncio.run(runner.session_service.create_session(
        app_name=app_name, user_id='player1', session_id=turn_session_id
    ))
    
    for event in runner.run(user_id='player1', session_id=turn_session_id, new_message=content):
        if hasattr(event, 'is_final_response') and event.is_final_response():
            return event.content.parts[0].text
        if hasattr(event, 'content') and event.content and getattr(event.content, 'parts', None):
            part_text = getattr(event.content.parts[0], 'text', None)
            if part_text: 
                response_text = part_text
                
    return response_text

def get_adk_verified_move(player_active, ai_active, api_key: str):
    """Initializes agents dynamically with the user's API key and runs the Actor-Critic loop."""
    
    # 1. Set the key for the current runtime
    os.environ["GOOGLE_API_KEY"] = api_key
    
    # 2. Instantiate agents locally so they use the fresh API key
    challenger_agent = LlmAgent(
        name="ChallengerAgent",
        model="gemini-2.5-flash",
        instruction="""You are an expert Pokemon Trainer AI. Analyze the board state. Consider Type advantages and Speed.
        Choose ONE move from your available moves.
        Respond STRICTLY in JSON format: {"reasoning": "your strategic thoughts here", "action": "Exact Move Name"}"""
    )

    referee_agent = LlmAgent(
        name="RefereeAgent",
        model="gemini-2.5-flash",
        instruction="""You are a strict game referee. Verify: Does the proposed move exactly match a name in the AI's 'available_moves' list?
        Respond STRICTLY in JSON format: {"status": "VALID" or "INVALID", "message": "Explain your reason"}"""
    )

    challenger_runner = InMemoryRunner(agent=challenger_agent, app_name='poke_challenger')
    referee_runner = InMemoryRunner(agent=referee_agent, app_name='poke_referee')

    # 3. Build Board State
    board_state = json.dumps({
        "my_pokemon": {
            "name": ai_active['name'], "hp": ai_active['hp'], "speed": ai_active['speed'], 
            "types": ai_active['types'], "available_moves": [
                {"name": m['name'], "power": m['power'], "type": m['type']} for m in ai_active['moves']
            ]
        },
        "enemy_pokemon": {
            "name": player_active['name'], "hp": player_active['hp'], 
            "speed": player_active['speed'], "types": player_active['types']
        }
    }, indent=2)
    
    dialogue_log = ""
    
    # 4. Execute Actor-Critic Loop
    for attempt in range(1, 4):
        dialogue_log += f"**Attempt {attempt}**\n\n"
        
        prompt_challenger = f"Current board state:\n{board_state}\n\nWhat move do you choose?"
        chal_response = run_agent_sync(challenger_runner, prompt_challenger).strip()
        
        chal_json = extract_json(chal_response)
        if chal_json:
            proposed_move = chal_json.get("action", "Unknown")
            reasoning = chal_json.get("reasoning", "No reasoning provided.")
            dialogue_log += f"🗣️ **Challenger:** I choose `{proposed_move}`. *{reasoning}*\n\n"
        else:
            dialogue_log += f"🗣️ **Challenger [Parse Error]:** Raw output:\n`{chal_response}`\n\n"
            continue 
            
        prompt_referee = f"Board state:\n{board_state}\n\nProposed move: {proposed_move}\nIs this valid?"
        ref_response = run_agent_sync(referee_runner, prompt_referee)
        
        ref_json = extract_json(ref_response)
        if ref_json:
            status = ref_json.get("status", "INVALID")
            message = ref_json.get("message", "No message provided.")
            
            if status == "VALID":
                dialogue_log += f"⚖️ **Referee [VALID]:** {message}\n"
                return proposed_move, dialogue_log
            else:
                dialogue_log += f"🛑 **Referee [INVALID]:** {message}\n\n---\n\n"
        else:
            dialogue_log += f"🛑 **Referee [Parse Error]:** Raw output:\n`{ref_response}`\n\n---\n\n"
            
    dialogue_log += "🚨 **System:** Negotiation failed after 3 attempts. Resorting to fallback."
    return ai_active['moves'][0]['name'], dialogue_log