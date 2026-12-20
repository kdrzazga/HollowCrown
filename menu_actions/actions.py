class MenuAction:
    def __init__(self, title):
        self.title = title

    def run(self):
        return


class NewGame(MenuAction):
    def __init__(self, app):
        super().__init__("New game")
        self.app = app

    def run(self):
        self.app.start_new_game()


class LoadGame(MenuAction):
    def __init__(self):
        super().__init__("Load game")


class Credits(MenuAction):
    def __init__(self):
        super().__init__("Credits")


class ExitGame(MenuAction):
    def __init__(self, app):
        super().__init__("Exit")
        self.app = app

    def run(self):
        self.app.userExit()
