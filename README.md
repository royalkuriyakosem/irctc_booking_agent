# Booking Agent

## Step 1: Set up and start backend

- Create a venv and activate it
- Create a `.env` file based on `.env.example`
- Install dependences: `pip install -r requirements.txt`
- Start the server: `python3 app/main.py`

## Step 2: Dynamically generate traces

- Navigate to the conversation folder
- Ensure `uv` is installed
- Create a `.env` file with `LITELLM_API_KEY`
- Modify intents in `main.py`. The `INTENT_SEQUENCE` array contains all the intents.
- Execute the trace generator script: `uv run main.py -n <number of turns> -m <number of conversations>`

Conversation logs will be saved in the `logs` folder.

In order to change the tool call execution or other details, modify the agent files in `backend/app/agent`. Disabling a few tools or modifying the system prompt will bring about a difference in the insights.