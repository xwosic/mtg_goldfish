import re
import emoji
import random
from pprint import pprint
import pandas as pd
import matplotlib.pyplot as plt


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

class mtg_emojis:
    island = ":desert_island:"
    mountain = ":desert::landslide::mount_fuji::mountain:" 
    cast = ":sparkles:"  # :dizzy: :star: 
    plains = ":sunrise:"
    fire = ":fire:"
    forest = ":national_park:"
    tap = ":right_arrow_curving_down:"
    land = ":flower_playing_cards:"
    turn_upkeep = ":hourglass_not_done:"
    turn_endstep = ":hourglass_done:"


class Card:
    enters_tapped = False
    cmc = 0
    adds = 0
    draw = 0
    summoning_sickness = False
    tapped = False
    on_resolve = 'battlefield'

    def __init__(self, **kwargs: dict):
        for k, v in kwargs.items():
            setattr(self, k, v)
        self.tapped = self.enters_tapped

    def tap(self):
        self.tapped = True
        print(emoji.emojize(f'    {mtg_emojis.tap}  tapping {self}'))

    def untap(self):
        self.tapped = False

    def __repr__(self):
        display_keys =  [
            'cmc',
            'adds',
            'draw',
        ]
        return self.__class__.__name__ \
            + f"({', '.join([f'{k}={v}' for k, v in self.__dict__.items() if k in display_keys and bool(k)])})"

    def resolve(self, player):
        if self.draw:
            player.draw(self.draw)

        return self.on_resolve

class Land(Card):
    cmc = 0
    adds = 1

    def __repr__(self):
        return f'{"Tap " if self.enters_tapped else ""}Land'


class Artifact(Card):
    pass


class Creature(Card):
    summoning_sickness = True


class Instant(Card):
    on_resolve = 'grave'


class Sorcery(Card):
    on_resolve = 'grave'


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
        self.mana_log = {}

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

    def log_mana(self):
        can_add_mana = lambda c: c.adds > 0
        sum_mana = sum((card.adds for card in filter(can_add_mana, self.battlefield)))
        self.mana_log[self.turn] = sum_mana

    def filter(self, cards: list[Card], type=None, cmc_lte=None, mana_source=None, nonland=None, adds_mana=None, draws_card=None):
        if type is not None:
            cards = filter(lambda c: isinstance(c, Land), cards)

        if cmc_lte is not None:
            cards = filter(lambda c: c.cmc <= cmc_lte, cards)

        if mana_source is not None:
            cards = filter(lambda c: not c.tapped and c.adds > 0 and not c.summoning_sickness, cards)

        if nonland is not None:
            cards = filter(lambda c: not isinstance(c, Land), cards)

        if adds_mana is not None:
            cards = filter(lambda c: c.adds > 0, cards)

        if draws_card is not None:
            cards = filter(lambda c: c.draw > 0, cards)

        return list(cards)

    def play_land(self):
        if self.land_slots > 0:
            lands = self.filter(self.hand, type=Land)
            if lands:
                land = lands.pop()
                self.hand.remove(land)
                self.battlefield.append(land)
                self.land_slots -= 1
                print(emoji.emojize(f'  {mtg_emojis.land} played {land}'))
                self.add_to_log(land)
                return True

    def count_mana(self):
        open_mana = 0
        for card in self.filter(self.battlefield, mana_source=True):
            open_mana += card.adds

        return open_mana

    def pay_mana(self, cost: int):
        open_mana = self.count_mana()
        if cost > open_mana:
            return False
        for mana_source in self.filter(self.battlefield, mana_source=True):
            if cost <= 0:
                break
            cost -= 1
            mana_source.tap()
        return True

    def cast_spell(self, card: Card):
        if self.pay_mana(card.cmc):
            self.hand.remove(card)
            destination = card.resolve(self)
            if destination == 'grave':
                self.grave.append(card)
            else:
                self.battlefield.append(card)
            self.battlefield.append(card)
            print(emoji.emojize(f'  {mtg_emojis.cast} cast {card}'))
            self.add_to_log(card)
            return True

    def cast_ramp(self):
        ramp = self.filter(self.hand, nonland=True, cmc_lte=self.count_mana(), adds_mana=True)
        success = True
        while success and ramp:
            success = self.cast_spell(ramp.pop())

    def cast_draw(self):
        draw_spell = self.filter(self.hand, nonland=True, cmc_lte=self.count_mana(), draws_card=True)
        if draw_spell:
            self.cast_spell(draw_spell[0])

    def cast_anything(self):
        anything = self.filter(self.hand, nonland=True, cmc_lte=self.count_mana())
        if anything:
            self.cast_spell(anything[0])

    def show_hand(self):
        print(f'  * hand: {self.hand}')

    def main(self):
        print('__main__')
        has_action = True
        while has_action:
            self.show_hand()
            self.play_land()
            self.cast_ramp()
            self.cast_draw()
            self.cast_anything()
            has_action = (
                (self.land_slots and self.filter(self.hand, type=Land))
                or
                (self.filter(self.hand, cmc_lte=self.count_mana(), nonland=True))
            )

    def combat(self):
        print('__combat__')

    def end_step(self):
        print('__end_step__')
        self.discard(self.hand_size - 7)
        self.log_mana()

    def stats(self):
        print(emoji.emojize(f'{mtg_emojis.turn_upkeep} ---turn: {self.turn}, hand size: {len(self.hand)}'))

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

    def plot_mana_source_per_turn(self):
        self.df = pd.DataFrame.from_dict(self.mana_log, orient='index', columns=['mana sources'])
        self.df.index.name = 'turn'
        print(self.df)
        return self.df


if __name__ == '__main__':
    data = {}
    for i in range(30):
        test_deck = []
        test_deck += [Land(enters_tapped=False)] * 29
        test_deck += [Land(enters_tapped=True)] * 11
        test_deck += [Artifact(enters_tapped=False, adds=1, cmc=2)] * 1
        test_deck += [Artifact(enters_tapped=False, adds=1, cmc=2)] * 9
        test_deck += [Sorcery(cmc=2, draw=1)] * 6
        test_deck += [Sorcery(cmc=3, draw=2)] * 7
        test_deck.extend([Creature(enters_tapped=False, cmc=i%7+1) for i in range(36)])
        random.shuffle(test_deck)
        player = Player(test_deck, 8)
        player.play()
        pprint(player.log)
        pprint(player.mana_log)
        # data[i] = player.plot_mana_source_per_turn()
        data[i] = player.mana_log

    df = pd.DataFrame(data)
    df.index.name = 'turn'
    with plt.style.context("dark_background"):
        df.plot(
            kind="line",
            legend=False,
            grid=True,
            marker="o",
            figsize=(8, 4.5),
        )
        plt.show()
