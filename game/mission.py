from direct.gui.OnscreenText import OnscreenText
from panda3d.core import ClockObject, TextNode

from acts.narration import Caption
from game.controls import FirstPersonControls, Intent
from game.experience import Experience
from game.hud import Hud
from game.letter import Letter
from game.level import Level


class Mission:
    def __init__(self, app, level_path, font_path, message, objectives):
        self.app = app
        self.task_name = type(self).__name__
        self.longest_frame = 0.1
        self.help_seconds = 16.0
        self.help_text = (
            "W A S D run     Shift walk     Ctrl or C crouch     Space jump     E use     V change view     I character     Esc menu\n"
            "1 to 0 use the belt     Left mouse strike or shoot     Right mouse block     F lunge     G feint     Q parry     X dodge"
        )
        self.level = Level(app.loader, app.render, level_path)
        self.controls = FirstPersonControls(app)
        self.caption = Caption(app, font_path)
        self.hud = Hud(app, self.caption.font)
        self.experience = Experience(app.experience)
        self.letter = Letter(app, self.caption.font, message, "OBJECTIVES:", objectives, "Click or press E to begin")
        self.after_letter = self.begin
        self.leave = None
        self.title_seconds = 15.0
        self.title_shown = bool(app.act_title)
        self.act_title = OnscreenText(
            parent=app.a2dTopLeft, text=app.act_title, pos=(0.07, -0.12), scale=0.075, font=self.caption.font, fg=(0.93, 0.76, 0.42, 1),
            shadow=(0, 0, 0, 0.8), align=TextNode.ALeft, mayChange=True,
        )

    @property
    def running(self):
        return self.app.taskMgr.hasTaskNamed(self.task_name)

    @property
    def over(self):
        raise NotImplementedError

    def advance_world(self, dt, intent):
        raise NotImplementedError

    def start(self):
        self.resume()

    def begin(self):
        self.hud.show()
        self.caption.show(self.help_text)
        self.app.taskMgr.doMethodLater(self.help_seconds, self.hide_help, f"{self.task_name}-help")
        self.app.taskMgr.doMethodLater(self.title_seconds, self.hide_act_title, f"{self.task_name}-title")

    def hide_act_title(self, task):
        self.title_shown = False
        self.act_title.hide()
        return task.done

    def hide_help(self, task):
        self.caption.clear()
        return task.done

    def announce(self, text, background=None):
        self.app.taskMgr.remove(f"{self.task_name}-help")
        self.caption.show(text, background)

    def tell(self, text, seconds=8.0, background=None):
        self.announce(text, background)
        self.app.taskMgr.doMethodLater(seconds, self.hide_help, f"{self.task_name}-help")

    def complete(self, message, lines):
        self.app.experience = self.experience.total
        self.close("MISSION COMPLETE", message, lines, "Click or press E to see your experience", self.list_experience)

    def list_experience(self):
        going = "train between the acts" if self.app.ends_act else "return to the menu" if self.app.last_mission else "travel on"
        self.close("EXPERIENCE", "Deeds of this mission:", self.experience.summary(), f"Click or press E to {going}", self.leaving_by(self.app.finish_mission))

    def fail(self, message, lines):
        self.close("MISSION FAILED", message, lines, "Click or press E to try again", self.leaving_by(self.app.start_mission))

    def leaving_by(self, way_out):
        return lambda: setattr(self, "leave", way_out)

    def close(self, heading, message, lines, closing_text, after_letter):
        self.announce("")
        self.hud.hide()
        self.letter.remove()
        self.letter = Letter(self.app, self.caption.font, message, heading, lines, closing_text)
        self.letter.show()
        self.after_letter = after_letter

    def resume(self):
        self.controls.capture()
        if self.title_shown:
            self.act_title.show()
        if self.letter.open:
            self.letter.show()
        else:
            self.hud.show()
        self.app.taskMgr.add(self.advance, self.task_name)

    def pause(self):
        self.app.taskMgr.remove(self.task_name)
        self.controls.release()
        self.act_title.hide()
        self.letter.hide()
        self.hud.hide()

    def advance(self, task):
        if not self.controls.window_active:
            self.app.open_menu()
            return task.done
        intent = self.read_intent()
        if self.leave:
            self.leave()
            return task.done
        self.advance_world(min(self.longest_frame, ClockObject.getGlobalClock().getDt()), intent)
        if self.over:
            self.app.start_mission()
            return task.done
        return task.cont

    def read_intent(self):
        intent = self.controls.read()
        if not self.letter.open:
            return intent
        if self.letter.closed_by(intent.actions):
            self.after_letter()
        return Intent()

    def stop(self):
        self.pause()
        self.app.taskMgr.remove(f"{self.task_name}-help")
        self.app.taskMgr.remove(f"{self.task_name}-title")
        self.act_title.destroy()
        self.letter.remove()
        self.caption.remove()
        self.hud.remove()
        self.level.remove()
