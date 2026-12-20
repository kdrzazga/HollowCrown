class Plot:
    @property
    def holds_player(self):
        return False

    @property
    def speaker_place(self):
        return None

    @property
    def targets(self):
        return []

    def advance(self, dt, intent):
        return

    def player_intent(self, intent):
        return intent

    def show(self):
        return

    def hide(self):
        return

    def remove(self):
        return
