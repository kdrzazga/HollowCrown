from Townsman.townsman import Townsman


class RebelInformant(Townsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.title = "Rebel informant"
        self.wardrobe.wear(face="2", headgear="coif", layer="hood", colour="slate")
        self.set_general_speed(0.95)
