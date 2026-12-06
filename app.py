"""Pygame interface for learning and practising the Hi-Lo card count."""

import os
import webbrowser
from dataclasses import dataclass
from functools import lru_cache, partial
from pathlib import Path
from typing import Callable

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

from counting import DECKS, GOAL, GROUPS, Card, Practice, hi_lo, signed

WIDTH, HEIGHT = 1160, 760
LESSONS = {
    "intro": ("Start here", "Hi-Lo gives each face-up card a tag. Add the tags to get the running count."),
    "tag": ("Card values", "Choose the Hi-Lo value for one card. Learn the three rank groups by practising."),
    "running": ("Running count", "Start at zero. Reveal five cards and keep a running total in your head."),
    "dealer": ("Dealer challenge", "Track the running count across hands. Five correct answers in a row wins the challenge."),
    "true": ("True count", "Adjust the running count for how many decks are left in the shoe."),
}
COLORS = {
    "paper": "#F2EFE7", "white": "#FFFFFF", "ink": "#242B25", "muted": "#515F55",
    "line": "#CDD6CA", "green": "#205339", "felt": "#123F30", "felt_line": "#4A7562",
    "green_tint": "#E0EDDF", "warm_tint": "#F7E8D9", "warm": "#804419",
    "red": "#A52F38", "table_text": "#D6E8DD",
}
ASSETS = Path(__file__).with_name("assets")
FONTS = {"regular": "DejaVuSans.ttf", "bold": "DejaVuSans-Bold.ttf", "mono": "DejaVuSansMono.ttf"}
REVEAL_INTERVAL = 430
INTRO_VIDEO = "https://www.youtube.com/watch?v=WkGldDHLb5k"
NEXT_LESSON = {"tag": "running", "running": "dealer", "dealer": "true", "true": "intro"}


@lru_cache(maxsize=32)
def font(size, face):
    return pygame.font.Font(ASSETS / FONTS[face], size)


@dataclass
class Control:
    id: str
    box: pygame.Rect
    action: Callable


class Lab:
    def __init__(self, rng=None):
        self.practice = Practice(rng)
        self.tab = "intro"
        self.focus = ""
        self.controls = []
        self.tick_at = 0
        self.entry = ""
        self.entry_error = ""
        self.video_notice = ""
        self.stage = pygame.Surface((WIDTH, HEIGHT))

    @property
    def dealer(self):
        return self.practice.trainer

    @property
    def accepting_count(self):
        current = self.dealer.round
        return self.tab == "dealer" and current is not None and current.finished and current.answer is None

    def select(self, tab):
        self.tab = tab
        self.focus = "count-input" if self.accepting_count else "lesson-" + tab

    def open_video(self, seconds):
        try:
            opened = webbrowser.open(f"{INTRO_VIDEO}&t={seconds}s", new=2)
        except (OSError, webbrowser.Error):
            opened = False
        self.video_notice = "" if opened else "Open the YouTube links in the README."

    def deal(self):
        if self.dealer.deal():
            self.entry = self.entry_error = ""
            self.tick_at = pygame.time.get_ticks() + REVEAL_INTERVAL

    def new_shoe(self):
        self.dealer.new_shoe()
        self.entry = self.entry_error = ""

    def tick(self, now):
        current = self.dealer.round
        if self.tab == "dealer" and current is not None and not current.finished and now >= self.tick_at:
            self.dealer.advance()
            self.tick_at = now + REVEAL_INTERVAL
            if current.finished:
                self.focus = "count-input"

    def focus_count(self):
        self.focus = "count-input"

    def submit_count(self):
        if not self.accepting_count:
            return
        try:
            answer = int(self.entry)
        except ValueError:
            self.entry_error = "Enter a whole number, such as -2 or 4."
            self.focus_count()
            return
        self.dealer.check(answer)
        self.entry_error = ""
        self.focus = "next-hand"

    def panel(self, box, color, border=None, radius=12):
        pygame.draw.rect(self.stage, COLORS[color], box, border_radius=radius)
        if border:
            pygame.draw.rect(self.stage, COLORS[border], box, border_radius=radius, width=1)

    def text(self, value, x, y, size=16, *, color="ink", face="regular", anchor="topleft"):
        surface = font(size, face).render(value, True, COLORS[color])
        self.stage.blit(surface, surface.get_rect(**{anchor: (x, y)}))

    def paragraph(self, value, x, y, width, *, size=15, color="muted"):
        line = ""
        for word in value.split():
            trial = f"{line} {word}".strip()
            if line and font(size, "regular").size(trial)[0] > width:
                self.text(line, x, y, size, color=color)
                line = word
                y += size + 6
            else:
                line = trial
        self.text(line, x, y, size, color=color)

    def button(self, id, label, box, action, *, active=False, enabled=True):
        fill = "green" if active else "white" if enabled else "paper"
        self.panel(box, fill, "line", radius=7)
        self.text(label, *box.center, 14, color="white" if active else "ink" if enabled else "muted",
                  face="bold", anchor="center")
        if enabled:
            self.controls.append(Control(id, box, action))
            if id == self.focus:
                pygame.draw.rect(self.stage, COLORS["green"], box.inflate(6, 6), 2, border_radius=9)

    def note(self, heading, body, box, *, wrong=False):
        ink = "warm" if wrong else "green"
        self.panel(box, "warm_tint" if wrong else "green_tint", radius=8)
        self.text(heading, box.x + 14, box.y + 12, 16, face="bold", color=ink)
        self.paragraph(body, box.x + 14, box.y + 39, box.w - 28, size=14, color=ink)

    def card(self, card, box, *, large=False):
        if card is None:
            self.panel(box, "green", "table_text", radius=8)
            self.panel(box.inflate(-14, -14), "felt", "felt_line", radius=5)
            self.text("?", *box.center, 23, color="table_text", anchor="center")
            return
        color = "red" if card.suit in ("♥", "♦") else "ink"
        self.panel(box, "white", "line", radius=8)
        self.text(card.rank, box.x + 8, box.y + 5, 24 if large else 17, face="bold", color=color)
        self.text(card.suit, box.centerx, box.centery + 9, 47 if large else 29, color=color, anchor="center")

    def choices(self, options, selected, callback, y=352):
        for index, value in enumerate(options):
            self.button(f"choice-{index}", signed(value), pygame.Rect(60 + index * 92, y, 83, 40),
                        partial(callback, value), active=selected == value, enabled=selected is None)

    def draw(self):
        self.controls = []
        self.stage.fill(COLORS["paper"])
        self.text("Blackjack Count Trainer", 40, 25, 35, face="bold")
        self.text("Practise Hi-Lo from one card to a five-hand streak", 42, 72, 16, color="muted")
        for index, (tab, (title, _)) in enumerate(LESSONS.items()):
            self.button("lesson-" + tab, f"{index}  {title}", pygame.Rect(40 + index * 180, 106, 168, 38),
                        partial(self.select, tab), active=self.tab == tab)
        self.panel(pygame.Rect(40, 167, 310, 493), "white", "line")
        self.panel(pygame.Rect(369, 167, 751, 493), "felt")
        title, description = LESSONS[self.tab]
        self.text(title, 60, 188, 23, face="bold")
        self.paragraph(description, 60, 230, 270)
        {"intro": self.draw_intro, "tag": self.draw_tag, "running": self.draw_running,
         "dealer": self.draw_dealer, "true": self.draw_true}[self.tab]()
        hint = "Type a count     Enter  Check answer     Tab  Focus" if self.focus == "count-input" else (
            "0–4  Lessons     Tab  Focus     Enter  Activate     Esc  Exit")
        self.text(hint, 40, 703, 14, color="muted")
        self.draw_progression()
        return self.stage

    def draw_progression(self):
        next_lesson = NEXT_LESSON.get(self.tab)
        if next_lesson is None:
            return
        correct = self.practice.lesson_progress(self.tab)
        title = "Best streak" if self.tab == "dealer" else "Correct answers"
        self.text(f"{title}: {correct} / {GOAL}", 902, 697, 14, color="muted", anchor="topright")
        if correct == GOAL:
            label = "Back to start" if self.tab == "true" else "Next lesson"
            self.button("next-lesson", label, pygame.Rect(924, 683, 196, 41),
                        partial(self.select, next_lesson), active=True)

    def draw_intro(self):
        self.text("Watch on YouTube", 60, 310, 16, face="bold")
        self.text("Blackjack Apprenticeship", 60, 336, 14, color="muted")
        self.button("watch-basics", "Hi-Lo basics  ·  1:20", pygame.Rect(60, 367, 267, 38),
                    partial(self.open_video, 80))
        self.button("watch-rounds", "Practice rounds  ·  4:50", pygame.Rect(60, 417, 267, 38),
                    partial(self.open_video, 290))
        if self.video_notice:
            self.paragraph(self.video_notice, 60, 467, 267, size=14, color="warm")
        self.button("start-practice", "Start lesson 1", pygame.Rect(60, 577, 267, 43),
                    partial(self.select, "tag"), active=True)

        self.text("Hi-Lo card values", 393, 189, 19, face="bold", color="white")
        for index, (group, score) in enumerate(zip(GROUPS, (1, 0, -1))):
            box = pygame.Rect(394 + index * 237, 233, 224, 79)
            self.panel(box, "white", radius=8)
            self.text(group, box.centerx, 244, 14, color="muted", anchor="midtop")
            self.text(signed(score), box.centerx, 288, 25, color="green", face="bold", anchor="center")

        self.text("Worked example", 394, 348, 16, face="bold", color="white")
        example = (Card("5", "♠"), Card("K", "♦"), Card("3", "♣"))
        running = 0
        for index, card in enumerate(example):
            x = 429 + index * 111
            self.card(card, pygame.Rect(x, 385, 58, 81))
            running += hi_lo(card.rank)
            self.text(signed(hi_lo(card.rank)), x + 29, 478, 17, color="table_text",
                      face="mono", anchor="midtop")
        self.text("Running count", 820, 399, 14, color="table_text")
        self.text(signed(running), 819, 423, 32, color="white", face="bold")
        self.note("Start at zero with a new shoe",
                  "Count the cards as they turn face up. Carry the total forward from one hand to the next.",
                  pygame.Rect(394, 524, 700, 104))

    def draw_tag(self):
        p = self.practice
        self.text("What is this card’s value?", 60, 304, 15, face="bold")
        self.choices((1, 0, -1), p.tag_answer, p.answer_tag, y=335)
        self.button("next-card", "Next card", pygame.Rect(60, 397, 267, 38),
                    p.new_tag, enabled=p.tag_answer is not None)
        self.text(f"Correct: {p.correct} / {p.attempts}", 60, 451, 14, color="muted")
        for index, (group, tag) in enumerate(zip(GROUPS, (1, 0, -1))):
            self.text(group, 60, 518 + index * 33, 15)
            self.text(signed(tag), 326, 518 + index * 33, 15, face="mono", color="green", anchor="topright")
        self.text("Identify the card value", 393, 189, 19, face="bold", color="white")
        self.card(p.tag_card, pygame.Rect(687, 263, 112, 150), large=True)
        if p.tag_answer is not None:
            correct = hi_lo(p.tag_card.rank)
            title = "Correct" if p.tag_answer == correct else "Check the rank group"
            self.note(title, f"{p.tag_card.rank} is in the {GROUPS[1 - correct]} group, so its Hi-Lo value is {signed(correct)}.",
                      pygame.Rect(394, 478, 700, 119), wrong=p.tag_answer != correct)

    def draw_running(self):
        p = self.practice
        self.text(f"Cards revealed: {p.sequence_revealed} / {len(p.sequence)}", 60, 302, 15, face="bold")
        self.button("reveal", "Reveal next card", pygame.Rect(60, 337, 267, 39),
                    p.reveal_sequence_card, enabled=not p.sequence_complete)
        if p.sequence_complete:
            self.text("What is the running count?", 60, 405, 15, face="bold")
            self.choices(p.sequence_choices, p.sequence_answer, p.answer_sequence, y=437)
        self.button("next-sequence", "New sequence", pygame.Rect(60, 511, 267, 39),
                    p.new_sequence, enabled=p.sequence_answer is not None)
        self.text("Track all revealed cards", 393, 189, 19, face="bold", color="white")
        for index in range(p.sequence_revealed):
            self.card(p.sequence[index], pygame.Rect(470 + index * 112, 266, 96, 132), large=True)
        if p.sequence_answer is not None:
            breakdown = self.breakdown(p.sequence)
            correct = p.sequence_total
            self.note("Correct" if p.sequence_answer == correct else "Check the running count",
                      f"Start at 0. {breakdown} gives {signed(correct)}.",
                      pygame.Rect(394, 478, 700, 119), wrong=p.sequence_answer != correct)

    def draw_true(self):
        p = self.practice
        self.text("What is the true count?", 60, 310, 15, face="bold")
        self.choices(p.true_choices, p.true_answer, p.answer_true, y=346)
        self.button("next-true", "Next example", pygame.Rect(60, 412, 267, 39),
                    p.new_true_count, enabled=p.true_answer is not None)
        self.note("Use the decks remaining", "Divide the running count by the number of decks left.",
                  pygame.Rect(60, 503, 267, 113))
        self.text("Count per deck", 393, 189, 19, face="bold", color="white")
        for x, label, value in ((440, "Running count", signed(p.running_example)),
                                (765, "Decks remaining", str(p.decks_example))):
            self.panel(pygame.Rect(x, 260, 280, 139), "white", "line")
            self.text(label, x + 140, 281, 15, color="muted", anchor="midtop")
            self.text(value, x + 140, 341, 40, face="bold", anchor="center")
        self.text("÷", 742, 331, 25, color="white", anchor="center")
        if p.true_answer is not None:
            correct = p.true_total
            self.note("Correct" if p.true_answer == correct else "Check the division",
                      f"{signed(p.running_example)} ÷ {p.decks_example} = {signed(correct)}.",
                      pygame.Rect(394, 478, 700, 119), wrong=p.true_answer != correct)

    def breakdown(self, cards):
        return "  ·  ".join(f"{card.label} {signed(hi_lo(card.rank))}" for card in cards)

    def draw_dealer(self):
        state = self.dealer
        current = state.round
        self.text("Correct streak", 60, 304, 14, face="bold")
        self.text(f"{state.streak} / {GOAL}" if not state.won else f"{state.streak} in a row",
                  326, 302, 16, face="mono", color="green", anchor="topright")
        label = "Challenge won" if state.won else "Count after the hand finishes"
        self.text(label, 60, 334, 14, color="green" if state.won else "muted")
        self.draw_count_input()
        self.button("check-count", "Check count", pygame.Rect(60, 430, 267, 39),
                    self.submit_count, enabled=self.accepting_count, active=self.accepting_count)
        self.button("next-hand", "Deal hand" if current is None else "Next hand", pygame.Rect(60, 489, 267, 39),
                    self.deal, enabled=state.can_deal)
        # A new shoe is available after an answer, so unfinished cards stay in the counted hand.
        self.button("new-shoe", "New shoe", pygame.Rect(60, 544, 267, 37), self.new_shoe,
                    enabled=current is not None and current.answer is not None)
        if self.entry_error:
            self.paragraph(self.entry_error, 60, 594, 265, size=13, color="warm")
        elif current and current.answer is not None and not state.can_deal:
            self.paragraph("The shoe is nearly empty. Start a new one.", 60, 594, 265, size=13)

        self.text("Practice table", 393, 187, 19, face="bold", color="white")
        self.text(f"{DECKS}-deck shoe", 1095, 191, 14, color="table_text", anchor="topright")
        if current is None:
            heading = "Ready to deal"
            body = "The running count starts at 0. Count each face-up card and carry the total into the next hand."
            self.note(heading, body, pygame.Rect(394, 479, 700, 126))
            return
        self.text(f"Hand {state.hands}", 1095, 217, 13, color="table_text", anchor="topright")
        self.draw_hand(current.dealer, "Dealer", 240)
        self.draw_hand(current.player, "Player", 365)
        if current.answer is not None:
            if current.reached_goal:
                heading = "You win! Five hands counted correctly."
            elif current.correct:
                heading = "Correct running count"
            else:
                heading = "Count missed. Streak reset."
            tags = self.breakdown(current.revealed)
            body = f"From {signed(current.before)}: {tags}. New running count {signed(state.running)}."
            self.note(heading, body, pygame.Rect(394, 486, 700, 147), wrong=not current.correct)
        elif current.finished:
            self.note("Enter the running count",
                      "Include cards from this hand and the previous hands in this shoe.",
                      pygame.Rect(394, 486, 700, 126))
        else:
            self.text("Count each card when it turns face up.", 394, 511, 16, color="table_text")

    def draw_count_input(self):
        box = pygame.Rect(60, 369, 267, 42)
        editing = self.accepting_count and self.focus == "count-input"
        self.panel(box, "white" if self.accepting_count else "paper", "green" if editing else "line", radius=7)
        self.text(self.entry or "Running count", box.x + 12, box.y + 11, 15, face="mono",
                  color="ink" if self.entry else "muted")
        if editing:
            x = box.x + 12 + font(15, "mono").size(self.entry)[0]
            pygame.draw.line(self.stage, COLORS["green"], (x, 378), (x, 401), 2)
        if self.accepting_count:
            self.controls.append(Control("count-input", box, self.focus_count))

    def draw_hand(self, hand, label, y):
        self.text(label, 394, y + 32, 15, face="bold", color="white")
        spacing = min(68, 597 // max(1, len(hand)))
        for index, card in enumerate(hand):
            self.card(card, pygame.Rect(480 + index * spacing, y, min(58, spacing - 4), 81))

    def handle(self, event, point=None):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for control in self.controls:
                if control.box.collidepoint(point):
                    self.focus = control.id
                    control.action()
                    return
        elif event.type == pygame.TEXTINPUT and self.focus == "count-input" and self.accepting_count:
            candidate = self.entry + event.text
            if len(candidate) <= 4 and all(char in "+-0123456789" for char in candidate):
                if not any(char in "+-" for char in candidate[1:]):
                    self.entry = candidate
                    self.entry_error = ""
        elif event.type == pygame.KEYDOWN:
            self.handle_key(event)

    def handle_key(self, event):
        if event.key == pygame.K_TAB:
            ids = [control.id for control in self.controls]
            direction = -1 if event.mod & pygame.KMOD_SHIFT else 1
            here = ids.index(self.focus) if self.focus in ids else (-1 if direction > 0 else 0)
            self.focus = ids[(here + direction) % len(ids)]
        elif self.focus == "count-input" and self.accepting_count:
            if event.key == pygame.K_BACKSPACE:
                self.entry = self.entry[:-1]
            elif event.key == pygame.K_RETURN:
                self.submit_count()
            elif event.key == pygame.K_a and event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META):
                self.entry = ""
        elif pygame.K_0 <= event.key <= pygame.K_4:
            self.select(tuple(LESSONS)[event.key - pygame.K_0])
        elif event.key == pygame.K_RETURN:
            action = next((control.action for control in self.controls if control.id == self.focus), None)
            if action:
                action()


def viewport(size):
    width, height = size
    scale = min(width / WIDTH, height / HEIGHT)
    result = pygame.Rect(0, 0, max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale)))
    result.center = (width // 2, height // 2)
    return result


def main():
    pygame.display.init()
    pygame.font.init()
    window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Blackjack Count Trainer")
    clock = pygame.time.Clock()
    lab = Lab()
    lab.draw()
    running = True
    editing = False
    pygame.key.stop_text_input()
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
                break
            point = None
            if hasattr(event, "pos"):
                view = viewport(window.get_size())
                point = ((event.pos[0] - view.x) * WIDTH / view.width,
                         (event.pos[1] - view.y) * HEIGHT / view.height)
            lab.handle(event, point)
            lab.draw()
        lab.tick(pygame.time.get_ticks())
        wants_input = lab.focus == "count-input" and lab.accepting_count
        if wants_input != editing:
            if wants_input:
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
            editing = wants_input
        view = viewport(window.get_size())
        window.fill(COLORS["paper"])
        window.blit(pygame.transform.smoothscale(lab.draw(), view.size), view)
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()


if __name__ == "__main__":
    main()
