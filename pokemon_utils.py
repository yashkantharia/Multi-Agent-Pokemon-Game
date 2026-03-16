import requests
import random
import functools

@functools.lru_cache(maxsize=32)
def get_type_relations(attack_type):
    """Fetches and caches the elemental multipliers for a given move type."""
    url = f"https://pokeapi.co/api/v2/type/{attack_type.lower()}"
    try:
        data = requests.get(url).json()['damage_relations']
        return {
            'double': [t['name'] for t in data['double_damage_to']],
            'half': [t['name'] for t in data['half_damage_to']],
            'zero': [t['name'] for t in data['no_damage_to']]
        }
    except:
        return {'double': [], 'half': [], 'zero': []}

def get_type_multiplier(attack_type, defender_types):
    relations = get_type_relations(attack_type)
    multiplier = 1.0
    for def_type in defender_types:
        if def_type in relations['double']: multiplier *= 2.0
        elif def_type in relations['half']: multiplier *= 0.5
        elif def_type in relations['zero']: multiplier *= 0.0
    return multiplier

def fetch_pokemon_data():
    """Fetches a random Pokemon, safely extracting damage-dealing moves."""
    poke_id = random.randint(1, 151) 
    url = f"https://pokeapi.co/api/v2/pokemon/{poke_id}"
    data = requests.get(url).json()
    
    hp = next(stat['base_stat'] for stat in data['stats'] if stat['stat']['name'] == 'hp')
    speed = next(stat['base_stat'] for stat in data['stats'] if stat['stat']['name'] == 'speed')
    types = [t['type']['name'] for t in data['types']]
    
    # Pre-filter to ensure we only get moves that deal damage
    valid_moves = []
    # Check up to 15 random moves to find 4 damage dealers to avoid heavy API looping
    for m in random.sample(data['moves'], min(15, len(data['moves']))):
        move_info = requests.get(m['move']['url']).json()
        if move_info.get('power'):
            valid_moves.append({
                "name": move_info['name'].title().replace("-", " "), 
                "power": move_info['power'],
                "accuracy": move_info['accuracy'] or 100,
                "type": move_info['type']['name']
            })
            if len(valid_moves) == 4:
                break
            
    if not valid_moves:
        valid_moves.append({"name": "Tackle", "power": 40, "accuracy": 100, "type": "normal"})
        
    return {
        "name": data['name'].capitalize(),
        "hp": hp,
        "max_hp": hp,
        "speed": speed,
        "types": types,
        "sprite_front": data['sprites']['front_default'],
        "sprite_back": data['sprites']['back_default'],
        "moves": valid_moves
    }