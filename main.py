import re
import random
from pprint import pprint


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
    summoning_sickness = False
    tapped = False

    def __init__(self, **kwargs: dict):
        for k, v in kwargs.items():
            setattr(self, k, v)
        self.tapped = self.enters_tapped

    def tap(self):
        self.tapped = True

    def untap(self):
        self.tapped = False

    def __repr__(self):
        return 'Card'


class Land(Card):
    cmc = 0
    adds = 1

    def __repr__(self):
        return f'{"Tap " if self.enters_tapped else ""}Land'


class Artifact(Card):
    def __repr__(self):
        return f'{"Tapped " if self.enters_tapped else ""}Artifact'


class Creature(Card):
    summoning_sickness = True

    def __repr__(self):
        return 'Creature'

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
        self.turns = turns
        if len(test_deck) != 99:
            raise ValueError
        self.deck = deck
        self.hand: list[Card] = []
        self.battlefield: list[Card] = []
        self.exile: list[Card]= []
        self.grave: list[Card] = []
        self.log: dict[int, list[Card]] = {}

    @property
    def hand_size(self):
        return len(self.hand)

    def draw(self, x=1):
        if x > 0:
            for _ in range(x):
                self.hand.append(self.deck.pop())

    def discard(self, x=1):
        if x > 0:
            for _ in range(x):
                self.grave.append(self.hand.pop())

    def opening_hand(self):
        self.draw(7)

    def untap(self):
        print('__untap__')
        self.land_slots = 1
        for card in self.battlefield:
            card.untap()
            card.summoning_sickness = False

    def upkeep(self):
        print('__upkeep__')

    def draw_step(self):
        print('__draw_step__')
        self.draw()

    def add_to_log(self, card: Card):
        if self.turn not in self.log:
            self.log[self.turn] = []
        self.log[self.turn].append(card)

    def filter(self, cards: list[Card], type=None, cmc_lte=None):
        result = []
        if type is not None:
            result.extend([card for card in cards if isinstance(card, type)])

        if cmc_lte is not None:
            result.extend([card for card in cards if card.cmc <= cmc_lte])

        return result

    def play_land(self):
        if self.land_slots > 0:
            lands = self.filter(self.hand, type=Land)
            if lands:
                land = lands.pop()
                self.hand.remove(land)
                self.battlefield.append(land)
                self.land_slots -= 1
                print(f'  * played {land}')
                self.add_to_log(land)
                return True

    def count_mana(self):
        open_mana = 0
        for card in self.battlefield:
            if not card.tapped and not card.summoning_sickness:
                open_mana += card.adds
        print(f'open mana: {open_mana}')
        return open_mana

    def main(self):
        print('__main__')
        has_action = True
        while has_action:
            self.play_land()
            self.count_mana()
            has_action = (
                self.land_slots and self.filter(self.hand, type=Land)
                # or
                # self.filter(self.hand, cmc_lte=self.count_mana())
            )

    def combat(self):
        print('__combat__')

    def end_step(self):
        print('__end_step__')
        self.discard(self.hand_size - 7)

    def stats(self):
        print(f'---turn: {self.turn}, hand size: {len(self.hand)}')

    def play(self):
        self.opening_hand()
        for turn in range(1, self.turns + 1):
            self.turn = turn
            self.stats()
            self.untap()
            self.upkeep()
            self.draw_step()
            self.main()
            self.combat()
            self.main()
            self.end_step()
            self.stats()


if __name__ == '__main__':
    # print(re.search('cmc(\d+)', 'artifact__cmc3__adds_2__tapped').group(1))
    test_deck = []
    # test_deck.extend([Land(enters_tapped=False) for _ in range(25)])
    test_deck += [Land(enters_tapped=False)] * 25
    test_deck += [Land(enters_tapped=True)] * 11
    test_deck += [Artifact(enters_tapped=False, adds=1, cmc=2)] * 10
    test_deck.extend([Creature(enters_tapped=False, adds=1 if i%7 == 1 else 0, cmc=i%7) for i in range(53)])
    random.shuffle(test_deck)
    player = Player(test_deck, 6)
    player.play()
    pprint(player.log)
