from pathlib import Path

from direct.gui import DirectGuiGlobals as Gui
from direct.gui.DirectGui import DirectButton, DirectFrame
from panda3d.core import Filename

from menu_actions.actions import Credits, ExitGame, LoadGame, NewGame


class MainMenu:
    def __init__(self, app):
        self.burgundy = (0.35, 0.04, 0.10, 1)
        self.button_colors = (0.22, 0.02, 0.06, 1), (0.14, 0.01, 0.04, 1), (0.50, 0.08, 0.16, 1), (0.22, 0.02, 0.06, 1)
        self.text_color = (0.96, 0.90, 0.80, 1)
        self.button_width = 0.56
        self.button_height = 0.13
        self.gap = 0.03
        self.margin = 0.05
        self.text_scale = 0.085
        self.text_drop = 0.022

        self.font = app.loader.loadFont(Filename.fromOsSpecific(str(Path(__file__).resolve().parent / "MagicSchoolOne.ttf")).getFullpath())
        self.font.setPixelsPerUnit(90)
        self.actions = [NewGame(app), LoadGame(), Credits(), ExitGame(app)]
        self.width = self.button_width + 2 * self.gap
        self.height = len(self.actions) * (self.button_height + self.gap) + self.gap
        self.panel = DirectFrame(
            parent=app.a2dBottomLeft,
            pos=(self.margin, 0, self.margin),
            frameSize=(0, self.width, 0, self.height),
            frameColor=self.burgundy,
        )
        self.buttons = [self.create_button(row, action) for row, action in enumerate(self.actions)]

    def show(self):
        self.panel.show()

    def hide(self):
        self.panel.hide()

    def create_button(self, row, action):
        top = self.height - self.gap - row * (self.button_height + self.gap)
        return DirectButton(
            parent=self.panel,
            pos=(self.width / 2, 0, top - self.button_height / 2),
            frameSize=(-self.button_width / 2, self.button_width / 2, -self.button_height / 2, self.button_height / 2),
            frameColor=self.button_colors,
            relief=Gui.FLAT,
            text=action.title,
            text_font=self.font,
            text_fg=self.text_color,
            text_scale=self.text_scale,
            text_pos=(0, -self.text_drop),
            command=action.run,
        )
