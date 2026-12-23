from pathlib import Path

from direct.gui import DirectGuiGlobals as Gui
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import Filename, TextNode


class StatsScreen:
    def __init__(self, app):
        self.app = app
        self.width, self.height = 2.5, 1.8
        self.left = -self.width / 2 + 0.08
        self.row_height, self.shop_row_height = 0.105, 0.09
        self.text_scale, self.small_scale, self.title_scale = 0.052, 0.040, 0.075
        self.ink = (0.88, 0.82, 0.70, 1)
        self.dim_ink = (0.55, 0.52, 0.46, 1)
        self.gold = (0.93, 0.76, 0.42, 1)
        self.button_color = (0.20, 0.16, 0.12, 1)
        self.opened = False
        self.spending = False
        self.after_spending = None
        self.purse, self.point_price = None, 0
        font_path = Path(__file__).resolve().parents[1] / "acts" / "intro" / "resources" / "BLKCHCRY.TTF"
        self.font = app.loader.loadFont(Filename.fromOsSpecific(str(font_path)).getFullpath())
        self.panel = DirectFrame(parent=app.aspect2d, frameColor=(0.05, 0.04, 0.04, 0.94), frameSize=(-self.width / 2, self.width / 2, -self.height / 2, self.height / 2))
        self.content = None
        self.panel.hide()
        app.accept("i", self.toggle)

    @property
    def sheet(self):
        return self.app.sheet

    def toggle(self):
        mission = self.app.mission
        if self.spending or self.app.console.opened:
            return
        if self.opened:
            self.close()
            mission.resume()
        elif mission and mission.running:
            mission.pause()
            self.open()

    def open(self):
        self.opened = True
        self.show_sheet()
        self.panel.show()

    def close(self):
        self.opened = False
        self.panel.hide()

    def open_for_training(self, after):
        self.sheet.convert(self.app.experience)
        self.spending, self.after_spending = True, after
        self.open()

    def open_for_service(self, purse, point_price, after):
        self.purse, self.point_price = purse, point_price
        self.spending, self.after_spending = True, after
        self.open()

    def buy_point(self):
        if self.purse.can_pay(self.point_price):
            self.sheet.ley_points += 1
            self.purse.pay(self.point_price)

    @property
    def hint(self):
        if self.purse:
            return f"Master Oduvar sells one Ley point for {self.point_price} silver. Spend Ley points on training and grafts."
        if self.spending:
            return "Spend your Ley points before the next act."
        return "Spend Ley points at the end of an act, or with Master Oduvar in Lower Esk.     I  close"

    def finish_training(self):
        self.spending = False
        self.purse = None
        self.close()
        self.after_spending()

    def show_sheet(self):
        if self.content:
            self.content.removeNode()
        self.content = self.panel.attachNewNode("stats")
        top = self.height / 2 - 0.12
        self.write("SER ALDREN VEY", (0, top), self.title_scale, self.gold, TextNode.ACenter)
        silver = f"      Silver: {self.purse.silver}" if self.purse else ""
        worn = [piece.name for piece in self.sheet.wares if piece.worn]
        silver += f"      Gear: {', '.join(worn)}" if worn else ""
        self.write(f"Experience: {self.app.experience}      Ley points: {self.sheet.ley_points}{silver}", (0, top - 0.09), self.text_scale, self.ink, TextNode.ACenter)
        self.write(self.hint, (0, top - 0.16), self.small_scale, self.dim_ink, TextNode.ACenter)
        row = top - 0.29
        row_height = self.shop_row_height if self.purse else self.row_height
        self.write("TRAINING", (self.left, row), self.text_scale, self.gold)
        for training in self.sheet.trainings.values():
            row -= row_height
            self.show_training(training, row)
        row -= row_height * 1.3
        self.write("GRAFTS", (self.left, row), self.text_scale, self.gold)
        for slot in self.sheet.grafts:
            row -= row_height
            self.show_graft(slot, row)
        bottom = -self.height / 2 + 0.09
        if self.purse:
            self.show_shop(bottom)
        if self.spending:
            self.button("Continue", (0.65 if self.purse else 0, bottom), self.finish_training, True)

    def show_shop(self, bottom):
        self.button(f"Ley point  ({self.point_price} silver)", (-0.55, bottom), lambda: self.spend(self.buy_point), self.purse.can_pay(self.point_price), self.small_scale)
        for piece, place in zip(self.sheet.wares, (-0.75, 0.0, 0.75)):
            label = f"{piece.name}: owned" if piece.worn else f"{piece.name}  ({piece.price} silver)"
            self.button(label, (place, bottom + 0.09), lambda piece=piece: self.spend(self.sheet.buy, piece, self.purse), not piece.worn and self.purse.can_pay(piece.price), self.small_scale)
        effects = "     ".join(f"{piece.name}: {piece.effect}" for piece in self.sheet.wares)
        self.write(effects, (0, bottom + 0.165), self.small_scale, self.dim_ink, TextNode.ACenter)

    def show_training(self, training, row):
        ranks = "I" * training.rank + "." * (self.sheet.highest_training - training.rank)
        self.write(training.name, (self.left, row), self.text_scale, self.ink)
        self.write(ranks, (self.left + 0.36, row), self.text_scale, self.gold)
        self.write(training.effect, (self.left + 0.66, row), self.small_scale, self.dim_ink)
        if self.spending and training.rank < self.sheet.highest_training:
            self.button(f"+ {self.sheet.training_cost(training)}", (self.width / 2 - 0.2, row), lambda: self.spend(self.sheet.train, training), self.sheet.can_train(training))

    def show_graft(self, slot, row):
        self.write(slot.name, (self.left, row), self.text_scale, self.ink)
        if slot.awake:
            self.write(f"{slot.chosen.name} {'I' * slot.rank}", (self.left + 0.36, row), self.text_scale, self.gold)
            self.write(slot.chosen.effect, (self.left + 0.9, row), self.small_scale, self.dim_ink)
            if self.spending and slot.rank < self.sheet.highest_graft:
                self.button(f"+ {self.sheet.strengthening_cost}", (self.width / 2 - 0.2, row), lambda: self.spend(self.sheet.strengthen, slot), self.sheet.can_strengthen(slot))
            return
        for number, option in enumerate(slot.options):
            place = (self.left + 0.36 + number * 0.95, row)
            label = f"{option.name}: {option.effect}"
            if self.spending:
                self.button(f"{label}  ({self.sheet.waking_cost})", (place[0] + 0.43, row), lambda option=option: self.spend(self.sheet.wake, slot, option), self.sheet.can_wake(slot), self.small_scale)
            else:
                self.write(label, place, self.small_scale, self.dim_ink)

    def spend(self, purchase, *items):
        purchase(*items)
        self.show_sheet()

    def write(self, text, place, scale, color, align=TextNode.ALeft):
        return OnscreenText(parent=self.content, text=text, pos=place, scale=scale, fg=color, font=self.font, align=align)

    def button(self, text, place, command, enabled, scale=None):
        return DirectButton(
            parent=self.content, text=text, pos=(place[0], 0, place[1] - 0.012), scale=scale or self.text_scale, text_font=self.font,
            text_fg=self.gold if enabled else self.dim_ink, frameColor=self.button_color, pad=(0.3, 0.15), relief=Gui.FLAT,
            command=command if enabled else None, state=Gui.NORMAL if enabled else Gui.DISABLED,
        )

    def remove(self):
        self.panel.destroy()
