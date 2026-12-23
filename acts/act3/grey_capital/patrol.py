from acts.act2.crucible.garrison import Garrison


class Patrol(Garrison):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.called_off = False

    def notices(self, stranger, sight):
        return not self.called_off and super().notices(stranger, sight)

    def call_off(self):
        self.called_off = True
        self.stand_down()
