"""The brain of the agents: a language model that runs in LM Studio.

Before you play: open LM Studio, load a model, and start the server (Developer > Start server).
"""
import json
import random
import urllib.error
import urllib.request

URL = "http://127.0.0.1:1234" # where the server of LM Studio listens
TIMEOUT = 120 # seconds to wait for an answer. The first one is slow if the model has to be loaded
TEMPERATURE = 0 # 0 always picks the answer the model likes most. Higher numbers make it more random

# DD. STATE
# state = {str: bool, int, float or str}
# interp. what the agent knows about the world. The language model reads the names, so they must be clear
state0 = {"danger ahead": True, "food": "to the left"}

# DD. ACTION
# action = [int, ...]
# interp. the same action array that Linear_QNet gives: a 1 in the place of the chosen action, and 0 in the rest
action0 = [0,1,0]


# FD. ask_server()
# Signature: str, dict | None -> dict
# purp. send a request to LM Studio and return its answer. Without LM Studio there is no game, so say why and stop
def ask_server(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error: # LM Studio answered, and it didn't like the request
        raise SystemExit(f"LM Studio refused the request: {error.read().decode(errors='replace')}")
    except (OSError, ValueError) as error:
        raise SystemExit(f"LM Studio doesn't answer at {URL} ({error}). Is its server started?")


# FD. loaded_model()
# Signature: None -> str
# purp. the name of the model that is loaded in LM Studio
def loaded_model():
    for model in ask_server("/api/v0/models").get("data", []):
        if model.get("state") == "loaded" and model.get("type") != "embeddings": # those can't chat
            return model["id"]
    raise SystemExit("LM Studio has no model loaded. Load one there, or write its name in MODEL")


# DD. LLM_BRAIN
# brain = LLMBrain()
# interp. a language model that chooses actions, where:
# - rules: the game, explained in plain words
# - actions: [str, ...], the name of each action
# - model: the name of the model in LM Studio. "" means the one that is loaded
# - answers, mistakes: how many times it was asked, and how many times its answer wasn't an action
# It doesn't learn, and it doesn't remember its last move. To make it better, change the rules or the state
class LLMBrain:
    def __init__(self, rules, actions, model=""):
        self.rules = rules
        self.actions = actions
        self.model = model
        self.answers = 0
        self.mistakes = 0

    # FD. choose()
    # Signature: STATE -> ACTION
    # purp. ask the language model for the next action. If its answer isn't an action, choose one at random
    def choose(self, state):
        if not self.model:
            self.model = loaded_model()
        name = self.read_answer(ask_server("/v1/chat/completions", self.write_question(state)))
        self.answers += 1
        if name not in self.actions:
            self.mistakes += 1
            name = random.choice(self.actions)
        return [int(name == action) for action in self.actions]

    # FD. write_question()
    # Signature: STATE -> dict
    # purp. the rules and the state, as LM Studio expects them. The "enum" only lets the model answer with one of the actions
    def write_question(self, state):
        schema = {"type": "object", "properties": {"action": {"type": "string", "enum": self.actions}},
                  "required": ["action"], "additionalProperties": False}
        facts = "\n".join(f"{name}: {self.in_words(value)}" for name, value in state.items())
        return {
            "model": self.model,
            "temperature": TEMPERATURE,
            "messages": [{"role": "system", "content": self.rules}, {"role": "user", "content": facts}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "move", "strict": True, "schema": schema}},
        }

    # FD. in_words()
    # Signature: bool, int, float or str -> str
    # purp. a value as a person would say it
    def in_words(self, value):
        if isinstance(value, bool):
            return "yes" if value else "no"
        return str(value)

    # FD. read_answer()
    # Signature: dict -> str | None
    # purp. the name of the action inside the answer of LM Studio, or None if there isn't one
    def read_answer(self, answer):
        try:
            return json.loads(answer["choices"][0]["message"]["content"])["action"]
        except (KeyError, IndexError, TypeError, ValueError):
            return None
