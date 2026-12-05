class Rule:
    """
    A rule is a manual condition that, if met, will be used to select an intent, bypassing the smart intent classifier.
    """
    def __init__(self, *conditions):
        self.conditions = conditions
        self.intent = None

    def __eq__(self, other):
        if not isinstance(other, Rule):
            return False
        if not isinstance(other, self.__class__):
            return False
        return self.conditions == other.conditions

    def __hash__(self):
        return hash((type(self), self.conditions))

    def __call__(self, prompt: str):
        pass


class StartsWith(Rule):
    """
    Checks if the prompt starts with any of the specified strings.
    """
    def __init__(self, *prefixes: str):
        super().__init__(prefixes)
        self.prefixes = prefixes

    def __call__(self, prompt: str):
        for prefix in self.prefixes:
            if prompt.startswith(prefix):
                return True
        return False


class EndsWith(Rule):
    """
    Checks if the prompt ends with any of the specified strings.
    """
    def __init__(self, *suffixes: str):
        super().__init__(suffixes)
        self.suffixes = suffixes

    def __call__(self, prompt: str):
        for suffix in self.suffixes:
            if prompt.endswith(suffix):
                return True
        return False


class Contains(Rule):
    """
    Checks if the prompt contains all the specified strings.
    """
    def __init__(self, *text: str):
        super().__init__(*text)
        self.strings = text

    def __call__(self, prompt):
        for string in self.strings:
            if string not in prompt:
                return False
        return True


class All(Rule):
    """
    Checks if all the rules passed are followed
    """
    def __init__(self, *rules):
        super().__init__(*rules)
        self.rules = rules

    def __call__(self, prompt: str):
        for rule in self.rules:
            if not rule(prompt):
                return False
        return True


class Any(Rule):
    """
    Checks if any of the rules passed are followed
    """
    def __init__(self, *rules):
        super().__init__(*rules)
        self.rules = rules

    def __call__(self, prompt: str):
        for rule in self.rules:
            if rule(prompt):
                return True
        return False


class Not(Rule):
    """
    Checks if the Inverse of the rule is followed
    """
    def __init__(self, rule: Rule):
        super().__init__(rule)
        self.rule = rule

    def __call__(self, prompt: str):
        return not self.rule(prompt)
