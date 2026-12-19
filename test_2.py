import random
import emoji
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


class mtg_emojis:
  island = ":desert_island:"
  mountain = ":desert::landslide::mount_fuji::mountain:"
  cast = ":sparkles:"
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
  on_resolve = "battlefield"

  def __init__(self, **kwargs):
    for k, v in kwargs.items():
      setattr(self, k, v)
    self.tapped = self.enters_tapped

  def tap(self):
    self.tapped = True

  def untap(self):
    self.tapped = False

  def __repr__(self):
    display_keys = ["cmc", "adds", "draw"]
    params = ", ".join(
        f"{k}={v}" for k, v in self.__dict__.items() if k in display_keys
    )
    return f"{self.__class__.__name__}({params})"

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
  on_resolve = "grave"


class Sorcery(Card):
  on_resolve = "grave"


class Player:

  def __init__(self, deck: list[Card], turns: int):
    self.turns = turns
    if len(deck) != 99:
      raise ValueError(f"Talia musi mieć 99 kart, a ma {len(deck)}")
    self.deck = deck
    self.hand: list[Card] = []
    self.battlefield: list[Card] = []
    self.exile: list[Card] = []
    self.grave: list[Card] = []
    self.log: dict[int, list[Card]] = {}
    self.mana_log: dict[int, int] = {}

  @property
  def hand_size(self):
    return len(self.hand)

  def draw(self, x=1):
    for _ in range(max(0, x)):
      if self.deck:
        self.hand.append(self.deck.pop())

  def discard(self, x=1):
    for _ in range(max(0, x)):
      if self.hand:
        self.grave.append(self.hand.pop())

  def opening_hand(self):
    self.draw(7)

  def untap(self):
    self.land_slots = 1
    for card in self.battlefield:
      card.untap()
      card.summoning_sickness = False

  def draw_step(self):
    self.draw()

  def add_to_log(self, card: Card):
    self.log.setdefault(self.turn, []).append(card)

  def log_mana(self):
    sum_mana = sum(card.adds for card in self.battlefield if card.adds > 0)
    self.mana_log[self.turn] = sum_mana

  def filter(
      self,
      cards: list[Card],
      type=None,
      cmc_lte=None,
      mana_source=None,
      nonland=None,
      adds_mana=None,
      draws_card=None,
  ):
    if type is not None:
      cards = filter(lambda c: isinstance(c, Land), cards)
    if cmc_lte is not None:
      cards = filter(lambda c: c.cmc <= cmc_lte, cards)
    if mana_source is not None:
      cards = filter(
          lambda c: not c.tapped and c.adds > 0 and not c.summoning_sickness,
          cards,
      )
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
        self.add_to_log(land)
        return True
    return False

  def count_mana(self):
    return sum(
        c.adds for c in self.filter(self.battlefield, mana_source=True)
    )

  def pay_mana(self, cost: int):
    if cost > self.count_mana():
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
      if destination == "grave":
        self.grave.append(card)
      else:
        self.battlefield.append(card)
      self.add_to_log(card)
      return True
    return False

  def cast_ramp(self):
    ramp = self.filter(
        self.hand, nonland=True, cmc_lte=self.count_mana(), adds_mana=True
    )
    success = True
    while success and ramp:
      success = self.cast_spell(ramp.pop())

  def cast_draw(self):
    draw_spell = self.filter(
        self.hand, nonland=True, cmc_lte=self.count_mana(), draws_card=True
    )
    if draw_spell:
      self.cast_spell(draw_spell[0])

  def cast_anything(self):
    anything = self.filter(self.hand, nonland=True, cmc_lte=self.count_mana())
    if anything:
      self.cast_spell(anything[0])

  def main(self):
    has_action = True
    while has_action:
      self.play_land()
      self.cast_ramp()
      self.cast_draw()
      self.cast_anything()
      has_action = bool(self.land_slots and self.filter(self.hand, type=Land)) or bool(
          self.filter(self.hand, cmc_lte=self.count_mana(), nonland=True)
      )

  def end_step(self):
    self.discard(self.hand_size - 7)
    self.log_mana()

  def play(self):
    self.opening_hand()
    for turn in range(1, self.turns + 1):
      self.turn = turn
      self.untap()
      self.draw_step()
      self.main()
      self.main()
      self.end_step()


# --- INTERFEJS STREAMLIT ---
st.set_page_config(page_title="MTG Mana Simulator", layout="wide")
st.title("Symulator krzywej many MTG (99 kart)")

with st.sidebar:
  st.header("Skład talii (suma = 99)")
  untapped_lands = st.slider("Zwykłe lądy (untapped)", 0, 60, 29)
  tapped_lands = st.slider("Tap lądy", 0, 60, 11)
  ramp_artifacts = st.slider("Artefakty ramp (CMC 2, +1 mana)", 0, 40, 10)
  draw_2 = st.slider("Sorcery draw 1 (CMC 2)", 0, 50, 6)
  draw_3 = st.slider("Sorcery draw 2 (CMC 3)", 0, 50, 7)

  non_creatures = (
      untapped_lands + tapped_lands + ramp_artifacts + draw_2 + draw_3
  )
  creatures_count = 99 - non_creatures

  if creatures_count < 0:
    st.error(f"Za dużo kart! Przekroczono limit 99 o {-creatures_count}.")
    st.stop()
  else:
    st.info(f"Pozostałe sloty (stworzenia): **{creatures_count}**")

  st.divider()
  st.header("Ustawienia symulacji")
  turns = st.slider("Liczba tur", 4, 15, 8)
  simulations = st.slider("Liczba gier (symulacji)", 1, 200, 30)
  seed = st.number_input(
      "Seed losowania (0 = losowy za każdym razem)", min_value=0, value=42
  )
  chart_mode = st.radio(
      "Tryb wykresu",
      ["Wszystkie gry + średnia", "Tylko średnia i przedział (min-max)"],
  )
  st.button("Uruchom ponownie")

if seed != 0:
  random.seed(seed)

# Uruchomienie symulacji
data = {}
sample_log = {}

for i in range(simulations):
  test_deck = []
  test_deck += [Land(enters_tapped=False)] * untapped_lands
  test_deck += [Land(enters_tapped=True)] * tapped_lands
  test_deck += [Artifact(enters_tapped=False, adds=1, cmc=2)] * ramp_artifacts
  test_deck += [Sorcery(cmc=2, draw=1)] * draw_2
  test_deck += [Sorcery(cmc=3, draw=2)] * draw_3
  test_deck.extend(
      [Creature(enters_tapped=False, cmc=j % 7 + 1) for j in range(creatures_count)]
  )
  random.shuffle(test_deck)

  player = Player(test_deck, turns)
  player.play()
  data[f"Gra {i+1}"] = player.mana_log
  if i == 0:
    sample_log = player.log

df = pd.DataFrame(data)
df.index.name = "turn"

total_lands = untapped_lands + tapped_lands
total_draw = draw_2 + draw_3
chart_title = (
    f"Źródła many na turę | Lands: {total_lands} ({tapped_lands} tap) | "
    f"Ramp: {ramp_artifacts} | Draw: {total_draw}"
)

# Rysowanie wykresu Matplotlib w stylu dark_background
with plt.style.context("dark_background"):
  fig, ax = plt.subplots(figsize=(10, 5))

  if chart_mode == "Wszystkie gry + średnia":
    df.plot(
        kind="line",
        ax=ax,
        legend=False,
        alpha=0.25,
        linewidth=1.2,
        color="#4fc3f7",
    )
    df.mean(axis=1).plot(
        kind="line",
        ax=ax,
        color="#ffca28",
        linewidth=3,
        marker="o",
        label="Średnia mana",
    )
    # ax.legend()
    # ax.legend(labels=["Średnia mana"])
  else:
    mean_s = df.mean(axis=1)
    min_s = df.min(axis=1)
    max_s = df.max(axis=1)
    mean_s.plot(
        kind="line",
        ax=ax,
        color="#ffca28",
        linewidth=3,
        marker="o",
        label="Średnia",
    )
    ax.fill_between(
        df.index,
        min_s,
        max_s,
        color="#4fc3f7",
        alpha=0.2,
        label="Zakres min–max",
    )
    ax.legend()

  ax.set_title(chart_title)
  ax.set_xlabel("Tura")
  ax.set_ylabel("Źródła many na stole")
  ax.grid(True, linestyle="--", alpha=0.35)
  plt.tight_layout()
  st.pyplot(fig)

# Metryki i podgląd szczegółów
col1, col2, col3 = st.columns(3)
col1.metric("Średnia mana w 4. turze", f"{df.loc[min(4, turns)].mean():.2f}")
col2.metric("Średnia mana w 6. turze", f"{df.loc[min(6, turns)].mean():.2f}")
col3.metric(
    f"Średnia mana w {turns}. turze", f"{df.loc[turns].mean():.2f}"
)

with st.expander("Podgląd zagrań z 1. symulacji (log)"):
  for t, cards in sample_log.items():
    st.write(f"**Tura {t}:** {', '.join(str(c) for c in cards)}")

with st.expander("Tabela danych ze wszystkich symulacji"):
  st.dataframe(df)
