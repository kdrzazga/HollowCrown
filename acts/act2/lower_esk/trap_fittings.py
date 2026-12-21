class TrapFittings:
    def __init__(self, part, marker, floor):
        self.part, self.marker, self.floor = part, marker, floor
        self.pipe_x, self.pipe_wall, self.pipe_length = 82.3, -11.2, 0.5
        self.pipe_radius, self.pipe_height = 0.15, 1.25
        self.button_wall, self.button_y, self.button_height = 92.5, -17.2, 1.25

    def build(self):
        x, wall, height = self.pipe_x, self.pipe_wall, self.floor + self.pipe_height
        mouth = wall - self.pipe_length
        pipe = self.part("Decor_FirePipe")
        pipe.tube(((x, wall, height), (x, mouth, height)), self.pipe_radius, 16, "iron", smooth=True)
        pipe.tube(((x, wall, height), (x, wall - 0.06, height)), self.pipe_radius + 0.05, 16, "iron")
        pipe.tube(((x, mouth + 0.01, height), (x, mouth - 0.004, height)), self.pipe_radius - 0.03, 16, "water")
        middle, face = self.floor + self.button_height, self.button_wall
        self.part("Decor_TrapPlate").box((face - 0.06, face), (self.button_y - 0.16, self.button_y + 0.16), (middle - 0.16, middle + 0.16), "stone")
        self.part("Decor_TrapButton").box((face - 0.14, face - 0.05), (self.button_y - 0.07, self.button_y + 0.07), (middle - 0.07, middle + 0.07), "brass")

    def place_markers(self):
        mouth = self.pipe_x, self.pipe_wall - self.pipe_length, self.floor + self.pipe_height
        self.marker("FirePipe", mouth)
        self.marker("HouseLight_Pipe", (mouth[0], mouth[1] - 1.6, mouth[2]))
        self.marker("TrapButton", (self.button_wall - 0.25, self.button_y, self.floor + self.button_height))
