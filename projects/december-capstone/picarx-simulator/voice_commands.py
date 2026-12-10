"""Bounded fuzzy matching; require a wake phrase before non-stop commands."""
from difflib import SequenceMatcher
import re


COMMANDS = {
    'stop': 'stop', 'guided course': 'guided', 'free course': 'free',
    'start driving': 'guided', 'look up': 'up', 'look ahead': 'ahead',
    'what do you see': 'scan',
}


def similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, left, right).ratio()


def match_command(text: str) -> str | None:
    words = re.sub(r'[^a-z ]', ' ', text.lower()).split()
    # Stop can bypass the wake phrase. A close stop spelling may safely cancel.
    if any(similarity(word, 'stop') >= 0.85 for word in words):
        return 'stop'
    # Never fuzzy-match an explicit negation into a movement command.
    if any(word in {'not', 'no', 'never', 'dont', 'don', 'cancel'} for word in words):
        return None
    if len(words) < 3:
        return None
    wake = ' '.join(words[:2])
    # Keep the car name independently recognizable; overall phrase similarity
    # alone could confuse unrelated speech with a driving request.
    name = 'sparky' if words[1] == 'sparkie' else words[1]
    if similarity(name, 'sparky') < 0.80 or similarity(wake, 'hey sparky') < 0.75:
        return None
    phrase = ' '.join(words[2:])
    if phrase in COMMANDS:
        return COMMANDS[phrase]
    scores = {}
    for candidate, command in COMMANDS.items():
        scores[command] = max(scores.get(command, 0), similarity(phrase, candidate))
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    command, score = ranked[0]
    if score >= 0.85 and score - ranked[1][1] >= 0.12:
        return command
    return None
