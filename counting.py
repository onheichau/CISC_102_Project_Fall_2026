"""Hi-Lo exercises and a dealer that counts only exposed cards."""

from dataclasses import dataclass, field
from random import Random

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("♠", "♥", "♦", "♣")
GOAL = 5
DECKS = 4
MIN_CARDS_TO_DEAL = 36
GROUPS = ("2–6", "7–9", "10, J, Q, K, A")
TRUE_COUNT_CASES = ((6, 2), (-6, 3), (8, 4), (0, 2), (4, 2), (9, 3), (-4, 2))


def hi_lo(rank):
    if rank in ("2", "3", "4", "5", "6"):
        return 1
    if rank in ("7", "8", "9"):
        return 0
    return -1


def signed(value):
    return f"{value:+d}" if value else "0"


@dataclass(frozen=True)
class Card:
    rank: str
    suit: str

    @property
    def label(self):
        return self.rank + self.suit


def hand_value(cards):
    aces = sum(card.rank == "A" for card in cards)
    total = sum(11 if card.rank == "A" else min(10, RANKS.index(card.rank) + 1)
                for card in cards)
    while aces and total > 21:
        aces -= 1
        total -= 10
    return total


class Shoe:
    def __init__(self, rng, decks=DECKS):
        self.cards = [Card(rank, suit) for _ in range(decks) for suit in SUITS for rank in RANKS]
        rng.shuffle(self.cards)

    def draw(self):
        return self.cards.pop()

    @property
    def remaining(self):
        return len(self.cards)


@dataclass(frozen=True)
class Deal:
    seat: str
    card: Card | None
    flip: bool = False


def plan_hand(shoe):
    """Deal in seat order. Both computer hands hit below 17 and stand on 17."""
    player = [shoe.draw()]
    dealer = [shoe.draw()]
    player.append(shoe.draw())
    dealer.append(shoe.draw())
    actions = [Deal("player", player[0]), Deal("dealer", dealer[0]),
               Deal("player", player[1]), Deal("dealer", None)]
    natural = hand_value(player) == 21 or hand_value(dealer) == 21
    if not natural:
        while hand_value(player) < 17:
            player.append(shoe.draw())
            actions.append(Deal("player", player[-1]))
    actions.append(Deal("dealer", dealer[1], flip=True))
    if not natural and hand_value(player) <= 21:
        while hand_value(dealer) < 17:
            dealer.append(shoe.draw())
            actions.append(Deal("dealer", dealer[-1]))
    return actions


@dataclass
class Round:
    events: list[Deal]
    before: int
    player: list[Card | None] = field(default_factory=list)
    dealer: list[Card | None] = field(default_factory=list)
    revealed: list[Card] = field(default_factory=list)
    position: int = 0
    answer: int | None = None
    correct: bool = False
    reached_goal: bool = False

    @property
    def finished(self):
        return self.position == len(self.events)

    @property
    def delta(self):
        return sum(hi_lo(card.rank) for card in self.revealed)


class DealerTrainer:
    def __init__(self, rng):
        self.rng = rng
        self.best_streak = 0
        self.new_shoe()

    def new_shoe(self):
        self.shoe = Shoe(self.rng)
        self.running = 0
        self.streak = 0
        self.hands = 0
        self.won = False
        self.round = None

    @property
    def can_deal(self):
        prior_finished = self.round is None or self.round.answer is not None
        return prior_finished and self.shoe.remaining >= MIN_CARDS_TO_DEAL

    def deal(self):
        if self.can_deal:
            self.round = Round(plan_hand(self.shoe), self.running)
            self.hands += 1
            return True
        return False

    def advance(self):
        round_state = self.round
        if round_state is None or round_state.finished:
            return
        action = round_state.events[round_state.position]
        hand = round_state.player if action.seat == "player" else round_state.dealer
        if action.flip:
            hand[1] = action.card
        else:
            hand.append(action.card)
        if action.card is not None:
            self.running += hi_lo(action.card.rank)
            round_state.revealed.append(action.card)
        round_state.position += 1

    def check(self, answer):
        round_state = self.round
        if round_state is None or not round_state.finished or round_state.answer is not None:
            return
        round_state.answer = answer
        round_state.correct = answer == self.running
        self.streak = self.streak + 1 if round_state.correct else 0
        self.best_streak = max(self.best_streak, self.streak)
        if not self.won and self.streak == GOAL:
            self.won = round_state.reached_goal = True


class Practice:
    def __init__(self, rng=None):
        self.rng = rng if rng is not None else Random()
        self.trainer = DealerTrainer(self.rng)
        self.correct = 0
        self.attempts = 0
        self.sequence_correct = 0
        self.true_correct = 0
        self.new_tag()
        self.new_sequence()
        self.new_true_count()

    def new_tag(self):
        self.tag_card = Card(self.rng.choice(RANKS), self.rng.choice(SUITS))
        self.tag_answer = None

    def answer_tag(self, value):
        if self.tag_answer is None:
            self.tag_answer = value
            self.attempts += 1
            self.correct += value == hi_lo(self.tag_card.rank)

    def new_sequence(self):
        shoe = Shoe(self.rng, decks=1)
        self.sequence = [shoe.draw() for _ in range(5)]
        self.sequence_revealed = 1
        self.sequence_answer = None
        self.sequence_total = sum(hi_lo(card.rank) for card in self.sequence)
        self.sequence_choices = self.choices(self.sequence_total)

    def reveal_sequence_card(self):
        self.sequence_revealed = min(self.sequence_revealed + 1, len(self.sequence))

    @property
    def sequence_complete(self):
        return self.sequence_revealed == len(self.sequence)

    def answer_sequence(self, value):
        if self.sequence_complete and self.sequence_answer is None:
            self.sequence_answer = value
            self.sequence_correct += value == self.sequence_total

    def new_true_count(self):
        self.running_example, self.decks_example = self.rng.choice(TRUE_COUNT_CASES)
        self.true_total = self.running_example // self.decks_example
        self.true_choices = self.choices(self.true_total)
        self.true_answer = None

    def answer_true(self, value):
        if self.true_answer is None:
            self.true_answer = value
            self.true_correct += value == self.true_total

    def lesson_progress(self, lesson):
        scores = {
            "tag": self.correct,
            "running": self.sequence_correct,
            "dealer": self.trainer.best_streak,
            "true": self.true_correct,
        }
        return min(scores.get(lesson, 0), GOAL)

    def choices(self, answer):
        candidates = [answer, *self.rng.sample([answer - 2, answer - 1, answer + 1, answer + 2], 2)]
        self.rng.shuffle(candidates)
        return candidates
