class Plot:
    @property
    def holds_player(self):
        return False

    @property
    def speaker_place(self):
        return None

    @property
    def company(self):
        return []

    @property
    def camera_turn(self):
        return 0.0

    @property
    def camera_shot(self):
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


class Storyline(Plot):
    def __init__(self, plots):
        self.plots = list(plots)

    @property
    def holder(self):
        return next((plot for plot in self.plots if plot.holds_player), None)

    @property
    def holds_player(self):
        return self.holder is not None

    @property
    def speaker_place(self):
        return self.holder.speaker_place

    @property
    def company(self):
        return self.holder.company

    @property
    def camera_turn(self):
        return self.holder.camera_turn

    @property
    def camera_shot(self):
        return self.holder.camera_shot

    @property
    def targets(self):
        return [target for plot in self.plots for target in plot.targets]

    def advance(self, dt, intent):
        for plot in self.plots:
            plot.advance(dt, intent)

    def player_intent(self, intent):
        return self.holder.player_intent(intent) if self.holder else intent

    def show(self):
        for plot in self.plots:
            plot.show()

    def hide(self):
        for plot in self.plots:
            plot.hide()

    def remove(self):
        for plot in self.plots:
            plot.remove()
