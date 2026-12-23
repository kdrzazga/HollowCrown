import bpy


class Pictures:
    def __init__(self, folder, materials):
        self.folder = folder
        self.materials = materials

    def material(self, file_name, size, roughness, glow=None):
        image = bpy.data.images.load(str(self.folder / file_name))
        image.scale(*size)
        image.pack()
        return self.materials.create(image.name.split(".")[0].title(), image, roughness, glow=glow)
