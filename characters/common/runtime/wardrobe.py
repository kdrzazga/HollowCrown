class Wardrobe:
    def __init__(self, character, choices, tints):
        self.character = character
        self.choices = choices
        self.tints = tints
        self.worn = {kind: next(iter(options)) for kind, options in {**choices, **tints}.items()}
        self.managed = self.expand_all()
        self.apply()

    def options(self, kind):
        return list((self.choices | self.tints)[kind])

    def expand_all(self):
        faces = self.options("face") if "face" in self.worn else [""]
        patterns = {pattern for options in self.choices.values() for parts in options.values() for pattern in parts}
        return {name for pattern in patterns for face in faces for name in (pattern.format(face=face), self.fitted(pattern, face))}

    def fitted(self, pattern, face):
        own = f"{pattern}.{face}"
        if "{" not in pattern and self.character.has_mesh(own):
            return own
        return pattern.format(face=face)

    def wear(self, **changes):
        for kind, option in changes.items():
            if option not in self.options(kind):
                raise ValueError(f"Unknown {kind} {option!r}; expected one of {self.options(kind)}")
        self.worn |= changes
        self.apply()

    def wear_next(self, kind):
        options = self.options(kind)
        self.wear(**{kind: options[(options.index(self.worn[kind]) + 1) % len(options)]})

    def wear_random(self, random):
        self.wear(**{kind: random.choice(self.options(kind)) for kind in self.worn})

    def apply(self):
        face = self.worn.get("face", "")
        visible = {self.fitted(pattern, face) for kind, options in self.choices.items() for pattern in options[self.worn[kind]]}
        for name in self.managed:
            part = self.character.mesh(name)
            if name in visible:
                part.show()
            else:
                part.hide()
        for kind, options in self.tints.items():
            for name, colour in options[self.worn[kind]].items():
                self.character.mesh(name).setColorScale(*colour, 1)

    def describe(self):
        return "     ".join(f"{kind}: {option}" for kind, option in self.worn.items())
