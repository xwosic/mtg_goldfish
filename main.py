import re


todo_test_deck = {
    'land': 25,
    'tapped__land': 11,
    'land__tapped__search_2_land_tapped': 1,
    'artifact__cmc1__adds_2': 1,  # sol ring
    'artifact__cmc2__adds_1': 6,  # arcane signet
    'artifact__cmc3__adds_2__tapped': 1,  # worn powerstone
    'sorcery__cmc2__search_1_land_tapped': 3,  # rampant growth
    'sorcery__cmc3__search_1_land_tapped__search_1_land_hand': 2,  # cultivate
    'sorcery__cmc3__search_1_land': 1,  # search for tomorrow
    'instant__cmc2__draw_1__put_land_from_hand_1': 1,  # growth spiral?
    'creature__cmc3__additional_land_2': 1,  # azusa
    'sorcery__cmc3__draw_2': 3,  # jace's triumph
    # fills to 99 with other
    # todo: later add casting other spells
}


class Card:
    # class regexes:
    #     cmc = 'cmc(\d+)'
    enters_tapped = False
    cmc = 0
    adds = 0
    haste = False

    def __init__(self, **kwargs: dict):
        for k, v in kwargs.items():
            setattr(self, k, v)


class Land(Card):
    cmc = 0
    adds = 1
    haste = True


class Artifact(Card):
    haste = True


# class Deck:
#     def __init__(self, deck: list[Card]):
#         # self.deck_dict = deck_dict
#         self.cards = deck

    # def populate_deck(self):
    #     cards = []
    #     for group_name, number in self.deck_dict.items():
    #         for _ in range(number):
    #             cards.append(Card(group_name))


class Player:
    def __init__(self, deck: list[Card], turns: int):
        self.deck = deck
        self.turns = turns
        self.hand = []

    def draw(self, x=1):
        for _ in range(x):
            self.hand.append(self.deck.pop())

    def opening_hand(self):
        self.draw(7)

    def untap(self):
        pass

    def upkeep(self):
        pass

    def first_main(self):
        pass

    def main(self):
        pass

    def combat(self):
        pass

    def end_step(self):
        pass

    def play(self):
        self.opening_hand()
        for turn in range(1, self.turns + 1):
            self.untap()
            self.upkeep()
            self.draw(1)
            print(turn, f'hand size: {len(self.hand)}')
            self.main()
            self.combat()
            self.main()
            self.end_step()
            

if __name__ == '__main__':
    # print(re.search('cmc(\d+)', 'artifact__cmc3__adds_2__tapped').group(1))
    test_deck = []
    test_deck.extend([Land(enters_tapped=False) for _ in range(25)])
    test_deck.extend([Land(enters_tapped=True) for _ in range(11)])
    test_deck.extend([Artifact(enters_tapped=False, adds=1, cmc=2) for _ in range(10)])
    test_deck.extend([Card(enters_tapped=False, adds=0, cmc=2) for _ in range(53)])
    player = Player(test_deck, 6)
    player.play()