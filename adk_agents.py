import json
import re
import uuid
import asyncio
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.genai import types

load_dotenv()

challenger_agent = LlmAgent(
    name="ChallengerAgent",
    model="gemini-2.5-flash",
    instruction="""You are an expert Pokemon Trainer AI. 
    Analyze the board state. Consider Type advantages and Speed.
    Choose ONE move from your available moves.
    Respond STRICTLY in JSON format with exactly two keys: 
    {"reasoning": "your strategic thoughts here", "action": "Exact Move Name"}"""
)

referee_agent = LlmAgent(
    name="RefereeAgent",
    model="gemini-2.5-flash",
    instruction="""You are a strict game referee. 
    Verify: Does the proposed move exactly match a name in the AI's 'available_moves' list?
    Respond STRICTLY in JSON format with exactly two keys: 
    {"status": "VALID" or "INVALID", "message": "Explain your validation or rejection reason"}"""
)

challenger_runner = InMemoryRunner(agent=challenger_agent, app_name='poke_challenger')
referee_runner = InMemoryRunner(agent=referee_agent, app_name='poke_referee')

def run_agent_sync(runner, prompt: str) -> str:
    content = types.Content(role='user', parts=[types.Part.from_text(text=prompt)])
    response_text = ""
    
    # 1. Generate a completely unique session ID for this single turn
    turn_session_id = str(uuid.uuid4())
    
    # 2. Explicitly create the session first to satisfy ADK's strict memory manager
    app_name = getattr(runner, 'app_name', 'pokemon_battle_app')
    asyncio.run(runner.session_service.create_session(
        app_name=app_name,
        user_id='player1',
        session_id=turn_session_id
    ))
    
    # 3. Now run the agent, passing in our newly registered session_id
    for event in runner.run(user_id='player1', session_id=turn_session_id, new_message=content):
        if hasattr(event, 'is_final_response') and event.is_final_response():
            return event.content.parts[0].text
            
        if hasattr(event, 'content') and event.content and getattr(event.content, 'parts', None):
            part_text = getattr(event.content.parts[0], 'text', None)
            if part_text: # Only capture if the text actually contains something
                response_text = part_text
                
    return response_text

def extract_json(text: str):
    """Robustly extracts a JSON object from a string, ignoring markdown and filler."""
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return None

def get_adk_verified_move(player_active, ai_active):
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
    
    for attempt in range(1, 4):
        dialogue_log += f"**Attempt {attempt}**\n\n"
        
        # 1. Challenger Turn
        prompt_challenger = f"Current board state:\n{board_state}\n\nWhat move do you choose?"
        chal_response = run_agent_sync(challenger_runner, prompt_challenger).strip()
        
        chal_json = extract_json(chal_response)
        if chal_json:
            proposed_move = chal_json.get("action", "Unknown")
            reasoning = chal_json.get("reasoning", "No reasoning provided.")
            dialogue_log += f"🗣️ **Challenger:** I choose `{proposed_move}`. *{reasoning}*\n\n"
        else:
            dialogue_log += f"🗣️ **Challenger [Parse Error]:** Raw output:\n`{chal_response}`\n\n"
            continue # Skip referee and force retry
            
        # 2. Referee Turn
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