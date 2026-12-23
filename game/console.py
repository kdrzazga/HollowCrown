from direct.gui import DirectGuiGlobals as Gui
from direct.gui.DirectGui import DirectEntry, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode


class Console:
    def __init__(self, app):
        self.app = app
        self.commands = {
            "god": self.switch_god,
            "hold timer": self.switch_timer,
            "level1.2 option A": lambda: self.visit_tollhouse("arrested"),
            "level1.2 option B": lambda: self.visit_tollhouse("freed"),
            "level2.1 option A": lambda: self.visit_lower_esk({"caelan_choice": "captured", "caelan": "dead"}),
            "level2.1 option B": lambda: self.visit_lower_esk({"caelan_choice": "escaping", "caelan": "dead"}),
            "level2.1 option C": lambda: self.visit_lower_esk({"caelan_choice": "escaping", "caelan": "alive"}),
            "level2.2 option A": lambda: self.visit_crucible({"caelan_choice": "escaping", "caelan": "alive", "fisherwoman": "freed"}),
            "level2.2 option B": lambda: self.visit_crucible({"caelan_choice": "escaping", "caelan": "dead", "fisherwoman": "freed"}),
            "level2.2 option C": lambda: self.visit_crucible({"caelan_choice": "captured", "caelan": "dead", "fisherwoman": "arrested", "silver": 20}),
            "level2.3 option A": lambda: self.visit_night_of_masks({"caelan": "alive", "koobah_companion": {"face": "2", "headgear": "coif", "layer": "hood", "colour": "slate"}, "bombs": 2}),
            "level2.3 option B": lambda: self.visit_night_of_masks({}),
            "level2.3 option C": lambda: self.visit_night_of_masks({"fisherwoman": "freed"}),
            "level3.1 option A": lambda: self.visit_grey_capital({"fisherwoman": "freed", "synod_roster": True, "bombs": 2, "koobah_companion": {"face": "2", "headgear": "coif", "layer": "hood", "colour": "slate"}}),
            "level3.1 option B": lambda: self.visit_grey_capital({"fisherwoman": "arrested", "synod_roster": True}),
            "level3.2 option A": lambda: self.visit_deepvault({"caelan": "alive", "brothers_freed": 3, "fisherwoman": "freed", "synod_roster": True, "bombs": 2}),
            "level3.2 option B": lambda: self.visit_deepvault({"caelan": "dead", "fisherwoman": "freed", "synod_roster": True}),
            "level3.2 option C": lambda: self.visit_deepvault({"caelan": "dead", "fisherwoman": "arrested", "synod_roster": True}),
        }
        self.adding_experience, self.adding_silver = "addxp", "addsilver"
        self.rows, self.row_height, self.margin = 8, 0.055, 0.04
        self.text_scale = 0.042
        self.opened = False
        self.replies = [f"Commands: {', '.join(self.commands)}, add xp <points>, add silver <pieces>"]
        self.height = (self.rows + 1) * self.row_height + 2 * self.margin
        self.panel = DirectFrame(parent=app.a2dTopLeft, frameColor=(0.02, 0.02, 0.03, 0.88), frameSize=(0, 4.0, -self.height, 0), suppressKeys=0)
        self.history = OnscreenText(
            parent=self.panel, pos=(self.margin, -self.margin - self.text_scale), scale=self.text_scale, fg=(0.80, 0.78, 0.72, 1), align=TextNode.ALeft, mayChange=True,
        )
        self.entry = DirectEntry(
            parent=self.panel, pos=(self.margin, 0, self.margin - self.height), scale=self.text_scale, width=60, numLines=1, relief=Gui.FLAT,
            frameColor=(0.10, 0.09, 0.11, 1), text_fg=(0.93, 0.76, 0.42, 1), suppressKeys=0, command=self.run,
        )
        self.panel.hide()
        app.accept("tab", self.toggle)

    def toggle(self):
        if self.app.stats.opened:
            return
        if self.opened:
            self.close()
            self.app.mission.resume()
        elif self.app.mission and self.app.mission.running:
            self.app.mission.pause()
            self.open()

    def open(self):
        self.opened = True
        self.show_replies()
        self.panel.show()
        self.await_command()

    def close(self):
        self.opened = False
        self.entry["focus"] = False
        self.panel.hide()

    def await_command(self):
        self.entry.enterText("")
        self.entry["focus"] = True

    def run(self, text):
        if not self.opened:
            return
        wanted = self.simplified(text)
        command = next((command for name, command in self.commands.items() if self.simplified(name) == wanted), None)
        if command:
            self.reply(f"> {text.strip()}")
            command()
        elif self.amount(wanted, self.adding_experience) is not None:
            self.reply(f"> {text.strip()}")
            self.add_experience(self.amount(wanted, self.adding_experience))
        elif self.amount(wanted, self.adding_silver) is not None:
            self.reply(f"> {text.strip()}")
            self.add_silver(self.amount(wanted, self.adding_silver))
        elif wanted:
            self.reply(f"Unknown command: {text.strip()}")
        if self.opened:
            self.await_command()

    def amount(self, wanted, command):
        number = wanted[len(command):]
        return int(number) if wanted.startswith(command) and number.lstrip("-").isdigit() else None

    def simplified(self, text):
        return "".join(text.lower().split())

    def reply(self, text):
        self.replies.append(text)
        self.show_replies()

    def show_replies(self):
        self.history.setText("\n".join(self.replies[-self.rows:]))

    def switch_god(self):
        self.app.set_invincible(not self.app.invincible)
        self.reply(f"Invincibility {'on' if self.app.invincible else 'off'}")

    def add_experience(self, points):
        self.app.mission.experience.earn("Added in the console", points)
        self.reply(f"Experience {points:+d}, total {self.app.mission.experience.total}")

    def add_silver(self, pieces):
        purse = self.app.mission.purse
        purse.add(max(pieces, -purse.silver))
        self.reply(f"Silver {pieces:+d}, total {purse.silver}")

    def switch_timer(self):
        self.app.timer_held = not self.app.timer_held
        self.reply(f"Timer {'held' if self.app.timer_held else 'running'}")

    def visit_tollhouse(self, fate):
        self.close()
        self.app.travel(1, {"fisherwoman": fate})

    def visit_lower_esk(self, story):
        self.close()
        self.app.travel(3, story)

    def visit_crucible(self, story):
        self.close()
        self.app.travel(4, story)

    def visit_deepvault(self, story):
        self.close()
        self.app.travel(7, story)

    def visit_grey_capital(self, story):
        self.close()
        self.app.travel(6, story)

    def visit_night_of_masks(self, story):
        self.close()
        self.app.travel(5, story)
