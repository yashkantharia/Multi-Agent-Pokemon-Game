import streamlit as st
import random
from pokemon_utils import fetch_pokemon_data, get_type_multiplier
from adk_agents import get_adk_verified_move

st.set_page_config(page_title="Multi-Agent Pokémon Battle", layout="centered")

if 'game_active' not in st.session_state:
    st.session_state.player_active = fetch_pokemon_data()
    st.session_state.ai_active = fetch_pokemon_data()
    st.session_state.battle_log = ["Battle started!"]
    st.session_state.game_active = True
    st.session_state.player_score = 0
    st.session_state.ai_score = 0
    st.session_state.last_ai_thoughts = ""

def execute_attack(attacker_data, defender_data, move, is_player):
    """Calculates STAB, Type Effectiveness, and applies damage."""
    log = []
    p_pts, ai_pts = 0, 0
    
    if random.randint(1, 100) > move['accuracy']:
        log.append(f"{attacker_data['name']} used {move['name']} but missed!")
        if is_player: ai_pts += 1
        else: p_pts += 1
        return log, p_pts, ai_pts

    stab = 1.5 if move['type'] in attacker_data['types'] else 1.0
    type_mult = get_type_multiplier(move['type'], defender_data['types'])
    damage = int(move['power'] * stab * type_mult)
    
    defender_data['hp'] -= damage
    log.append(f"{attacker_data['name']} used {move['name']}! Dealt {damage} damage.")
    
    if type_mult > 1.0: log.append("It's super effective!")
    elif type_mult > 0 and type_mult < 1.0: log.append("It's not very effective...")
    elif type_mult == 0.0: log.append("It had no effect!")
        
    if is_player: p_pts += 1
    else: ai_pts += 1
        
    return log, p_pts, ai_pts

st.title("🤖 Multi-Agent Pokémon Battle")
st.write(f"**Score** - You: {st.session_state.player_score} | AI: {st.session_state.ai_score}")

# --- Arena UI ---
col1, col2 = st.columns([1, 1])
with col2:
    st.subheader(f"Enemy {st.session_state.ai_active['name']}")
    ai_hp_pct = max(0.0, st.session_state.ai_active['hp'] / st.session_state.ai_active['max_hp'])
    st.progress(ai_hp_pct, text=f"HP: {st.session_state.ai_active['hp']}/{st.session_state.ai_active['max_hp']} | Spd: {st.session_state.ai_active['speed']}")
    st.image(st.session_state.ai_active['sprite_front'], width=150)
    
    # Render Actor-Critic Dialogue persistently
    if st.session_state.last_ai_thoughts:
        with st.expander("🧠 Actor-Critic Dialogue", expanded=True):
            st.markdown(st.session_state.last_ai_thoughts)
            
st.write("---")

with col1:
    st.image(st.session_state.player_active['sprite_back'], width=200)
    st.subheader(st.session_state.player_active['name'])
    player_hp_pct = max(0.0, st.session_state.player_active['hp'] / st.session_state.player_active['max_hp'])
    st.progress(player_hp_pct, text=f"HP: {st.session_state.player_active['hp']}/{st.session_state.player_active['max_hp']} | Spd: {st.session_state.player_active['speed']}")

# --- Battle Logic Inputs ---
st.write("### Choose Your Attack")

if st.session_state.game_active:
    move_cols = st.columns(4)
    for i, move in enumerate(st.session_state.player_active['moves']):
        with move_cols[i]:
            if st.button(f"{move['name']}\n({move['type'].capitalize()} | Pwr: {move['power']})", key=move['name']):
                
                with st.spinner("AI is strategizing..."):
                    ai_move_name, ai_thoughts = get_adk_verified_move(
                        st.session_state.player_active, 
                        st.session_state.ai_active
                    )
                    st.session_state.last_ai_thoughts = ai_thoughts
                    ai_move = next((m for m in st.session_state.ai_active['moves'] if m['name'] == ai_move_name), st.session_state.ai_active['moves'][0])
                    
                    # 1. Determine Turn Order based on Speed
                    if st.session_state.player_active['speed'] >= st.session_state.ai_active['speed']:
                        order = [
                            (st.session_state.player_active, st.session_state.ai_active, move, True),
                            (st.session_state.ai_active, st.session_state.player_active, ai_move, False)
                        ]
                    else:
                        order = [
                            (st.session_state.ai_active, st.session_state.player_active, ai_move, False),
                            (st.session_state.player_active, st.session_state.ai_active, move, True)
                        ]
                        
                    # 2. Execute Attacks
                    for attacker, defender, atk_move, is_player in order:
                        if attacker['hp'] > 0: # Only attack if not fainted
                            logs, p_pts, ai_pts = execute_attack(attacker, defender, atk_move, is_player)
                            st.session_state.battle_log.extend(logs)
                            st.session_state.player_score += p_pts
                            st.session_state.ai_score += ai_pts
                            
                            if defender['hp'] <= 0:
                                st.session_state.battle_log.append(f"{defender['name']} fainted! Game Over.")
                                st.session_state.game_active = False
                                break # Stop combat
                st.rerun()
else:
    if st.button("Play Again"):
        for key in list(st.session_state.keys()): del st.session_state[key]
        st.rerun()

# --- Battle Log ---
st.write("### Battle Log")
log_container = st.container(height=200)
with log_container:
    for log in reversed(st.session_state.battle_log):
        st.text(log)