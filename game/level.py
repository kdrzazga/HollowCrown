from panda3d.core import BitMask32, CollisionNode, CollisionPolygon, Filename, GeomVertexReader, NodePath, Point3, SamplerState


class Level:
    def __init__(self, loader, parent, path):
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing; run the level's build script in Blender")
        self.solid_mask = BitMask32.bit(1)
        self.people_mask = BitMask32.bit(2)
        self.smallest_area = 1e-6
        self.group_size = 12
        self.root = parent.attachNewNode(path.stem)
        self.model = loader.loadModel(Filename.fromOsSpecific(str(path)))
        self.model.reparentTo(self.root)
        self.sharpen_textures()
        self.solids = NodePath("solids")
        self.solids.reparentTo(self.root)
        for part in self.model.findAllMatches("**/Solid_*/+GeomNode"):
            self.create_solids(part)

    def sharpen_textures(self):
        for texture in self.model.findAllTextures():
            texture.setMinfilter(SamplerState.FT_linear_mipmap_linear)
            texture.setAnisotropicDegree(4)

    def create_solids(self, part):
        place = part.getMat(self.root)
        name = part.getParent().getName()
        group = self.solids.attachNewNode(f"{name}-group")
        for geom in part.node().getGeoms():
            corners = [triangle for triangle in self.triangles(geom, place) if self.area(triangle) > self.smallest_area]
            for start in range(0, len(corners), self.group_size):
                self.add_solid_group(group, name, corners[start:start + self.group_size])

    def add_solid_group(self, group, name, triangles):
        node = CollisionNode(name)
        node.setIntoCollideMask(self.solid_mask)
        node.setFromCollideMask(BitMask32.allOff())
        for triangle in triangles:
            node.addSolid(CollisionPolygon(*triangle))
        group.attachNewNode(node)

    @staticmethod
    def area(triangle):
        return (triangle[1] - triangle[0]).cross(triangle[2] - triangle[0]).length() / 2

    @staticmethod
    def triangles(geom, place):
        reader = GeomVertexReader(geom.getVertexData(), "vertex")
        points = [place.xformPoint(Point3(reader.getData3())) for _ in range(geom.getVertexData().getNumRows())]
        for primitive in geom.getPrimitives():
            plain = primitive.decompose()
            for index in range(plain.getNumPrimitives()):
                start = plain.getPrimitiveStart(index)
                yield [points[plain.getVertex(start + corner)] for corner in range(3)]

    def parts(self):
        return self.model.findAllMatches("**/+GeomNode")

    def part(self, name):
        part = self.model.find(f"**/{name}")
        if part.isEmpty():
            raise ValueError(f"{self.root.getName()} has no part {name}")
        return part

    def solids_of(self, name):
        return self.solids.findAllMatches(f"**/{name}")

    def marker(self, name):
        marker = self.model.find(f"**/{name}")
        if marker.isEmpty():
            raise ValueError(f"{self.root.getName()} has no marker {name}")
        return marker

    def markers(self, prefix):
        return self.model.findAllMatches(f"**/{prefix}_*")

    def remove(self):
        self.root.removeNode()
