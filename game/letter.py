import math
from pathlib import Path

from direct.gui.OnscreenText import OnscreenText
from panda3d.core import CardMaker, Filename, NodePath, Point2, TextNode, TextProperties, TextPropertiesManager, TransparencyAttrib


class LetterLayout:
    def __init__(self, font, header, lines, widest_sheet):
        self.font, self.header, self.lines = font, header, lines
        self.usual_width, self.widest_sheet = 1.34, max(1.34, widest_sheet)
        self.width_step, self.scale_step = 0.20, 0.004
        self.usual_scale, self.smallest_scale = 0.088, 0.040
        self.most_columns = 4
        self.margin, self.column_gap = 0.19, 0.12
        self.text_top, self.text_bottom = 0.55, -0.40
        self.heading_gap = 1.7
        self.widest_line = max((self.write(line).getWidth() for line in lines), default=0.0)
        self.arrange()

    def write(self, text, room=None):
        node = TextNode("measure")
        node.setFont(self.font)
        if room:
            node.setWordwrap(room)
        node.setText(text)
        return node

    @property
    def text_width(self):
        return self.width - 2 * self.margin

    @property
    def column_width(self):
        return (self.text_width - (self.count - 1) * self.column_gap) / self.count

    @property
    def columns(self):
        length = math.ceil(len(self.lines) / self.count) or 1
        return ["\n".join(self.lines[start:start + length]).strip("\n") for start in range(0, len(self.lines), length)]

    def choices(self):
        scales = math.floor((self.usual_scale - self.smallest_scale) / self.scale_step + 0.5)
        widths = math.ceil((self.widest_sheet - self.usual_width) / self.width_step)
        for smaller in range(scales + 1):
            for wider in range(widths + 1):
                for count in range(1, self.most_columns + 1):
                    yield self.usual_scale - smaller * self.scale_step, min(self.widest_sheet, self.usual_width + wider * self.width_step), count

    def arrange(self):
        for self.scale, self.width, self.count in self.choices():
            if self.fits():
                return
        self.count = 1
        self.measure_header()

    def measure_header(self):
        header = self.write(self.header, self.text_width / self.scale)
        self.lines_top = self.text_top + (header.getBottom() - self.heading_gap) * self.scale

    def fits(self):
        if self.count > 1 and self.widest_line * self.scale > self.column_width:
            return False
        self.measure_header()
        lowest = min((self.write(column, self.column_width / self.scale).getBottom() for column in self.columns), default=0.0)
        return self.lines_top + lowest * self.scale >= self.text_bottom

    def column_left(self, index):
        return self.margin - self.width / 2 + index * (self.column_width + self.column_gap)


class Sheet:
    def __init__(self, app, width, height):
        self.usual_width = 1.34
        self.cuts = 0.0, 0.15, 0.38, 0.62, 0.85, 1.0
        self.stretching = 1, 3
        picture = Path(__file__).resolve().parent / "resources" / "parchment.png"
        self.node = app.aspect2d.attachNewNode("letter")
        paper = NodePath("parchment")
        extra = (width - self.usual_width) / len(self.stretching)
        left = -width / 2
        for index, (start, end) in enumerate(zip(self.cuts, self.cuts[1:])):
            right = left + (end - start) * self.usual_width + (extra if index in self.stretching else 0.0)
            maker = CardMaker("parchment")
            maker.setFrame(left, right, -height / 2, height / 2)
            maker.setUvRange(Point2(start, 0), Point2(end, 1))
            paper.attachNewNode(maker.generate())
            left = right
        paper.flattenStrong()
        paper.reparentTo(self.node)
        paper.setTexture(app.loader.loadTexture(Filename.fromOsSpecific(str(picture))))
        paper.setTransparency(TransparencyAttrib.MAlpha)


class Letter:
    def __init__(self, app, font, message, heading, lines, closing_text):
        self.height = 1.70
        self.screen_edge = 0.06
        self.initial_scale = 1.9
        self.ink = (0.17, 0.10, 0.06, 1)
        self.red_ink = (0.46, 0.06, 0.07, 1)
        self.closing_text = closing_text
        self.closing_actions = {"strike", "use", "jump"}
        self.open = True

        self.prepare_styles()
        header = self.compose_header(message, heading)
        self.layout = LetterLayout(font, header, list(lines), 2 * (app.getAspectRatio() - self.screen_edge))
        self.sheet = Sheet(app, self.layout.width, self.height).node
        self.texts = [self.write(font, header, (self.layout.column_left(0), self.layout.text_top), self.layout.text_width)]
        for index, column in enumerate(self.layout.columns):
            self.texts.append(self.write(font, column, (self.layout.column_left(index), self.layout.lines_top), self.layout.column_width))
        self.texts.append(OnscreenText(parent=self.sheet, text=self.closing_text, pos=(0, -self.height / 2 - 0.07), scale=0.055, font=font, fg=(1, 1, 1, 1), align=TextNode.ACenter))
        self.hide()

    def write(self, font, text, place, room):
        scale = self.layout.scale
        return OnscreenText(parent=self.sheet, text=text, pos=place, scale=scale, font=font, fg=self.ink, align=TextNode.ALeft, wordwrap=room / scale)

    def prepare_styles(self):
        styles = TextPropertiesManager.getGlobalPtr()
        initial = TextProperties()
        initial.setTextColor(*self.red_ink)
        initial.setTextScale(self.initial_scale)
        styles.setProperties("letter-initial", initial)
        heading = TextProperties()
        heading.setTextColor(*self.red_ink)
        styles.setProperties("letter-heading", heading)

    @staticmethod
    def styled(style, text):
        return f"\1{style}\1{text}\2"

    def compose_header(self, message, heading):
        opening = self.styled("letter-initial", message[0]) + message[1:]
        return "\n".join((opening, "", self.styled("letter-heading", heading)))

    def closed_by(self, actions):
        if self.open and self.closing_actions.intersection(actions):
            self.open = False
            self.hide()
            return True
        return False

    def show(self):
        if self.open:
            self.sheet.show()

    def hide(self):
        self.sheet.hide()

    def remove(self):
        for text in self.texts:
            text.destroy()
        self.texts = []
        self.sheet.removeNode()
