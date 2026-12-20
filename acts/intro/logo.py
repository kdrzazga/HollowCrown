from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import ATS_none, Filename, LoaderOptions, TransparencyAttrib


class Logo:
    def __init__(self, app, image_path):
        self.height = 1.0
        sharp = LoaderOptions()
        sharp.setAutoTextureScale(ATS_none)
        texture = app.loader.loadTexture(Filename.fromOsSpecific(str(image_path)), loaderOptions=sharp)
        width = self.height * texture.getXSize() / texture.getYSize()
        self.image = OnscreenImage(parent=app.aspect2d, image=texture, scale=(width / 2, 1, self.height / 2))
        self.image.setTransparency(TransparencyAttrib.MAlpha)
        self.image.hide()

    def show(self):
        self.image.show()

    def hide(self):
        self.image.hide()
