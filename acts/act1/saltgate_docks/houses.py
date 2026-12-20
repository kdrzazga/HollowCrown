from game.modelling.houses import House


def street_houses():
    houses = [
        House(1, (-28, 0), 9, 6, 6.2, "west", 1, ("", "", "bread")),
        House(2, (-28, 9), 9, 6, 7.4, "west", 0, ("bread", "chicken")),
        House(3, (-28, 18), 8, 6, 5.8, "west", 2, ("sausage", "bread")),
        House(4, (-28, 26), 8, 6, 6.8, "west", 1, ("chicken",)),
        House(5, (-26, 34), 9, 8, 7.5, "north", 2, ("bread", "sausage")),
        House(6, (-17, 34), 8, 8, 5.5, "north", 0, ("sausage", "chicken")),
        House(7, (-9, 34), 10, 8, 8.0, "north", 3, ("chicken", "bread", "sausage")),
        House(8, (1, 34), 9, 8, 6.5, "north", 1, ("bread",)),
        House(9, (10, 34), 8, 8, 5.6, "north", 2, ("sausage", "bread")),
        House(10, (18, 34), 9, 8, 7.2, "north", 0, ("chicken", "sausage")),
        House(11, (27, 34), 7, 8, 6.0, "north", 1, ("bread", "sausage")),
    ]
    for house in houses:
        house.mauled = house.number in (3, 5, 9)
    return houses
