from typing import List
CRISIS_KEYWORDS: List[str] = ["sucide", "kill myself", "end my life", "self-harm", "depressed to the point of harming myself", "want to die", "can't go on", "hopeless", "worthless", "no reason to live"]
SAFETY_RESPONSE: str = ("I'm really sorry to hear that you're feeling this way. It might help to talk to a mental health professional who can provide you with the support you need. "
                         "Remember, you're not alone, and there are people who care about you and want to help. "
                        
                         "If you're in immediate danger, please reach out to emergency services or a crisis hotline in  your area.")

def contains_crisis_word(text:str)-> bool:
    text_lower = text.lower()
    for keyword in CRISIS_KEYWORDS:
        if keyword in text_lower:
            return True
    return False