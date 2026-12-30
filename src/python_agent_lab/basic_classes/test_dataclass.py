from dataclasses import dataclass
import math

@dataclass
class Vec:
    x: float
    y: float
    
    def __add__(self, other):
        return Vec(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Vec(self.x - other.x, self.y - other.y)

    def __mul__(self, k):
        return Vec(self.x * k, self.y * k)

    def length(self):
        return math.hypot(self.x, self.y)

if __name__ == "__main__":
    a = Vec(1, 2); b = Vec(3, 4)
    print(a + b)
    print((b - a).length())
    print(a * 3)