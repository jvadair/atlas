from sklearn.metrics.pairwise import cosine_similarity
from config import config
from intents import INTENTS, RULES
from misc import remove_unpronounceable
from voice import ask

END_CONVERSATION_INTENT = {
    "type": "function",
    "function": {
        "name": "exit",
        "description": "Exit the conversation loop when the user wants to end the interaction",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
}

if config.intents.model() == "sentence_transformers":
    from sentence_transformers import SentenceTransformer
    intent_model = SentenceTransformer("all-MiniLM-L6-v2")


    # =====================================
    # Create intent embeddings
    # =====================================

    INTENT_VECTORS = []

    for intent in INTENTS:
        INTENT_VECTORS.append((intent, intent_model.encode(intent.examples)))


    # =====================================
    # Classifier
    # =====================================

    def classify(text):
        # Process manual rules first
        for rule in RULES:
            if rule(text):
                return rule.intent, 1, None

        query_vector = intent_model.encode([text])
        results = []

        # Get similarity scores for each intent
        for intent, vectors in INTENT_VECTORS:
            scores = cosine_similarity(
                query_vector,
                vectors
            )[0]
            score = max(scores)
            results.append(
                (intent, float(score))
            )

        # Sort by highest score
        results.sort(
            key=lambda x: x[1],
            reverse=True
        )

        best = results[0]
        try:
            second = results[1]
        except IndexError:  # Handle case where there is only one intent
            return best[0], None, results

        if best[1] < config.sentence_transformers.min_confidence():
            return None, best[1], results

        if (best[1] - second[1]) < config.sentence_transformers.min_margin():
            return None, best[1], results

        return best[0], best[1], results


elif config.intents.model() == "llm":
    from ollama import ChatResponse
    from llm import ollama_client, build_system_prompt


    def execute_tool_calls(response: ChatResponse, prompt: str):
        if response.message.tool_calls:
            for tool_call in response.message.tool_calls:
                intent_name = tool_call.function.name
                args = tool_call.function.arguments
                # Find and execute the intent
                for intent in INTENTS:
                    if intent.name == intent_name:
                        intent(prompt, **args)


    def classify(text: str):
        # Process manual rules first
        matched_manual = False
        tools_avail = []
        conversation_history = [{"role": "user", "content": text}]
        for rule in RULES:
            if rule(text):
                print(f"Manual rule \"{rule.intent.name}\" matched. Atlas is thinking...")
                tool_def = {
                    "type": "function",
                    "function": {
                        "name": rule.intent.name,
                        "description": f"Execute the {rule.intent.name} intent",
                        "parameters": {
                            "type": "object",
                            **rule.intent.parameters_schema
                        }
                    }
                }
                tools_avail.append(tool_def)
                matched_manual = True

        if not matched_manual:
            print("Atlas is thinking...")
            tools_avail = []
            for intent in INTENTS:
                tool_def = {
                    "type": "function",
                    "function": {
                        "name": intent.name,
                        "description": f"Execute the {intent.name} intent",
                        "parameters": {
                            "type": "object",
                            **intent.parameters_schema
                        }
                    }
                }
                tools_avail.append(tool_def)

        # Use dynamic system prompt with current date context
        system_prompt = build_system_prompt()
        response = ollama_client.chat(
            model=config.llm.model(),
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": text}],
            tools=tools_avail,
            think=False,
            keep_alive=-1
        )
        print(response)
        while not response.message.tool_calls:
            # Add assistant response to history
            conversation_history.append({"role": "assistant", "content": response.message.content})
            # Get user follow-up
            follow_up = ask(remove_unpronounceable(response.message.content))
            conversation_history.append({"role": "user", "content": follow_up})
            response = ollama_client.chat(
                model=config.llm.model(),
                messages=[{"role": "system", "content": system_prompt}] + conversation_history,
                tools=tools_avail + [END_CONVERSATION_INTENT],
                think=False,
                keep_alive=-1
            )
            print(response)
        execute_tool_calls(response, text)
