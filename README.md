# 🤖 Multi-Agent Pokémon Battle Arena

An interactive, LLM-powered Pokémon battle simulator built with Python, Streamlit, and Google's Agent Development Kit (ADK). 

Unlike standard text-based LLM games that rely on a single prompt, this project utilizes an **Actor-Critic Multi-Agent Architecture** to prevent the AI from hallucinating rules, moves, or stats. The AI actively reasons about Type Effectiveness (e.g., Water beats Fire), Speed priority, and Same-Type Attack Bonus (STAB) before every turn, and you can watch its internal monologue play out in real-time.

[Live Demo](https://pokemon-agentic-battle.streamlit.app/)

## 🌟 Key Features

* **Actor-Critic Agent Loop:** A "Challenger" agent plots strategy while a strict "Referee" agent verifies the legality of the move.
* **Real-Time API Integration:** Dynamically fetches live Pokémon stats, sprites, and elemental types from the free [PokéAPI](https://pokeapi.co/).
* **Tactical Combat Engine:** Accurately calculates damage multipliers based on official Pokémon Type Effectiveness and STAB rules.
* **Transparent AI Reasoning:** The UI exposes the negotiation dialogue between the Actor and Critic agents so you can see exactly *why* the AI chose a specific attack.
* **Bring Your Own Key (BYOK):** Built-in UI for users to securely input their own Gemini API key, making it safe to host publicly on Streamlit Community Cloud.

## 🧠 Architecture: The Actor-Critic Pattern



When playing games, standard LLMs often hallucinate (e.g., inventing a move called "Super Mega Fire Beam"). This project solves that by splitting the AI into two specialized roles:

1.  **The Challenger (Actor):** Evaluates the current board state (HP, Speed, Elemental Types) and proposes a tactical move in JSON format, along with its strategic reasoning.
2.  **The Referee (Critic):** Receives the Challenger's proposed move and cross-references it strictly against the active Pokémon's actual move-set. If the move is invalid, the Referee rejects it and forces the Challenger to try again (up to 3 retries).

## 🚀 Getting Started (Local Development)

### Prerequisites
* Python 3.10+
* A free Google Gemini API Key ([Get one here](https://aistudio.google.com/app/apikey))

### Installation

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/yourusername/pokemon-multiagent.git](https://github.com/yourusername/pokemon-multiagent.git)
    cd pokemon-multiagent
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Set up your environment:**
    Create a `.env` file in the root directory and add your API key for seamless local testing:
    ```env
    GOOGLE_API_KEY=your_actual_api_key_here
    ```

4.  **Run the game:**
    ```bash
    streamlit run app.py
    ```

## 🌐 Web Deployment (Streamlit Community Cloud)

This app is production-ready for Streamlit Community Cloud. 

1. Ensure your `.env` file is listed in your `.gitignore` to prevent leaking your personal API key.
2. Deploy the repository to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Users visiting the web link will be prompted via the secure sidebar UI to enter their own Gemini API key before the AI opponents are activated.

## 📂 Project Structure

* `app.py`: The Streamlit frontend and UI state manager.
* `adk_agents.py`: The Google ADK backend handling session creation, async execution, and the Actor-Critic loop.
* `pokemon_utils.py`: The data engine responsible for querying the PokéAPI, caching elemental type relations, and calculating damage multipliers.

## Thanks to PokeAPI.co
https://pokeapi.co/docs/v2

## 👨‍💻 Author
**Yash Kantharia** *Data Professional & AI Engineer*
